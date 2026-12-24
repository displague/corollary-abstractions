"""One in-memory session for reports, calculations, references and conversation.

Only a human turn goes through the router. Neither quoted history nor a
generated reply is an instruction. An explanation belongs to its answer,
not to whichever calculation happens to be in memory.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import importlib.util
from pathlib import Path
import pickle
import re

import chat_library
import expression_engine
import claims
import concepts as concept_store
import object_roles
import relations
from chat_identity import Identity
import local_dialogue
from natural_chat import Conversation, UNDO, describe_change, plan
from natural_language import ALIASES, EXTRA, _amounts, _normalize
from quantity_memory import Comparison, QuantityMemory
from quantity_chat import Session as WordProblems
from reference_chat import References
from source_chat import Session as SourceSession, rate_registry
from rate_scenario import Scenario
from scale_chat import explain
from scale_reader import VERBS


WEIGHTS = Path(__file__).parent / "results" / "natural_reader_v2.pt"
INTRO = ("I'm Corollary. I keep track of what you tell me in this chat. "
         "I can work through examples with you and explain what I assumed.")
HELP = """Tell me about something you're doing, or ask about a relationship.
  I usually cycle 12 km a day. How far would I go in 5 days?
  How are speed and density related?
  (12 - 5) * 3
  True and not (False or False)
  If the radius grows by a third, how much bigger is the area of a circle?
You can ask what I remember, why I answered that way, or what I'm running.
Use 'laws' for formulas, 'compare' to inspect readings, 'reset' to forget this
session or 'quit' to leave."""
LOCAL = ("Open conversation uses local Ollama. It may see your message, "
         "recent turns and session facts. Its replies are unverified.")
PARTICIPANT_WARNING = ("Experimental participant reader for affirmative reports. I can mix up "
                       "roles and miss negation or doubt. Ask why to check the original words.")
WHY = re.compile(
    r"(?:why(?: is that| so)?|(?:can you )?explain(?: that| it| your answer)?|"
    r"show (?:me )?(?:your work|the math)|how did you (?:get|figure out) (?:that|there|that answer)|"
    r"how did you (?:work|figure) (?:that|it) out|how do you know(?: that)?|"
    r"what (?:did you assume|are you assuming)|"
    r"where did (?:that come from|you get that)|are you sure(?: about that)?)")
CHANGE = re.compile(
    r"%|\b(?:\d+(?:\.\d+)?\s*(?:times|x|percent)|" + "|".join((*VERBS, *EXTRA)) +
    r"|quarter|third|half|doubly|increas\w*|decreas\w*|grows?|shrinks?|"
    r"fixed|unchanged|instead of|scal(?:e|es|ing))\b")
EDIT = re.compile(r"\b(?:actually|scratch|undo|drop|ignore|meant|instead|only|original|"
                  r"back|leave|keep|retract|forget|restore|cancel|same|alone|make that)\b")
SELF = "I can use what you type here and my reference library. I can't see you or track your activity."


@dataclass(frozen=True)
class Answer:
    text: str
    basis: str = ""


class Chat:
    def __init__(self, *, compare=False, assist=False, local=False, weights=WEIGHTS, book=None,
                 registry=None, concepts=False, lessons=False, participants=False, profile=None,
                 expression=expression_engine.evaluate, candidate=None):
        from chat_profiles import selected

        # Experimental flags and explicitly injected readers remain independently reproducible.
        standard = not (local or assist or concepts or lessons or participants or compare
                        or book is not None or registry is not None or weights != WEIGHTS)
        if profile is None:
            profile = selected() if standard else "standard"
        if profile not in ("standard", "reuse"):
            raise ValueError("Unknown chat profile")
        self.profile = profile
        self.expression = expression
        self.candidate = candidate
        lessons = lessons or participants
        if lessons and (assist or local):
            raise ValueError("Word lessons run offline. Omit --assist and --local.")
        self.lessons = lessons
        concepts = concepts or lessons
        self.local = local
        self.weights = weights
        self.book = book
        readers = registry if registry is not None else rate_registry(weights.parent)
        if concepts and registry is None:
            concept_store.register(readers, weights.parent)
            relations.register(readers, weights.parent)
            object_roles.register(readers, weights.parent)
            claims.register(readers, weights.parent)
            if lessons:
                try:
                    import lesson_reader
                    import scope_reader
                except (ImportError, OSError) as exc:
                    raise ValueError("Offline word lessons require PyTorch.") from exc
                scope_reader.register(readers, weights.parent)
                lesson_reader.register(readers, weights.parent)
            if participants:
                try:
                    import participant_reader
                    participant_reader.register(readers, weights.parent)
                except (ImportError, OSError) as exc:
                    raise ValueError(f"Cannot load the participant reader: {exc}") from exc
        self.concept_binding = readers.bind("concepts", 1) if concepts else None
        self.relation_binding = readers.bind("relations", 1) if concepts else None
        self.object_binding = readers.bind("objects", 1) if concepts else None
        self.claim_binding = readers.bind("claims", 1) if concepts else None
        self.owner_binding = readers.bind("owners", 1) if concepts else None
        self.vocabulary_binding = readers.bind("report_vocabulary", 1) if self.owner_binding else None
        self.gap_binding = readers.bind("report_gap", 1) if lessons and self.vocabulary_binding else None
        self.speaker_binding = readers.bind("speaker", 1) if lessons else None
        self.participant_binding = readers.bind("participants", 1) if participants else None
        if participants and (self.participant_binding is None or self.participant_binding.load() is None):
            raise ValueError("Missing or invalid participant reader. Check the checkpoints "
                             "and the pinned WordNet archive (COROLLARY_WORDNET).")
        if lessons:
            for binding in (self.concept_binding, self.relation_binding, self.object_binding,
                            self.claim_binding, self.owner_binding, self.vocabulary_binding):
                if binding is None or binding.load() is None:
                    name = binding.capability if binding else "lesson"
                    raise ValueError(f"Missing or invalid {name} reader. See docs/DESIGN-external-verbs.md.")
            if registry is None:
                familiar = self.vocabulary_binding.load().familiar
                owners = self.owner_binding.load().models
                teachers = self.vocabulary_binding.load().models
                if (set(owners[0].vocab) != familiar or any(m.vocab != owners[0].vocab for m in owners)
                        or any(m.vocab != teachers[0].vocab for m in teachers)):
                    raise ValueError("The report and lesson vocabularies disagree.")
        self.use_concepts = concepts
        self.rate_binding = readers.bind("rates", 1) if book else None
        self.edit_weights = weights.parent / "rate-grammar" / "gru-11.pt"
        self.edit_reader = None
        self.edit_status = ("no checkpoint" if not self.edit_weights.is_file() else
                            "no PyTorch" if importlib.util.find_spec("torch") is None else "on demand")
        self.reader = ("no checkpoint" if not weights.is_file() else
                       "no PyTorch" if importlib.util.find_spec("torch") is None else "on demand")
        self.scale = Conversation(None, compare=compare, assist=assist)
        self._names = self._compile_names()
        self._clear()

    def _compile_names(self):
        names = set(self.scale.lexicon) | set(ALIASES)
        return re.compile(r"\b(?:" + "|".join(map(re.escape, sorted(names))) + r")\b")

    def _clear(self):
        if self.candidate is not None:
            self.candidate.reset()
        self.identity = Identity()
        self.comparison = None
        self.rates = QuantityMemory()
        prior = getattr(self, "problems", None)
        self.problems = WordProblems(self.weights.parent)
        if self.profile == "reuse" and prior is not None and prior.status == "loaded":
            # Reuse only the frozen readers within this chat. Never retain inputs or outputs.
            self.problems.models = prior.models
            self.problems.native = prior.native
            self.problems.links = prior.links
            self.problems.status = prior.status
        self.references = References(self.weights.parent)
        self.source = SourceSession(self.book, self.rate_binding) if self.book else None
        self.concepts = (concept_store.Store(self.concept_binding, self.relation_binding,
                                              self.object_binding, self.claim_binding, self.owner_binding,
                                              self.vocabulary_binding, self.gap_binding, self.speaker_binding)
                         if self.use_concepts else None)
        if self.participant_binding is not None:
            self.concepts.instances.participants = self.participant_binding
        self.scenario = None
        self.recent = []
        self.basis = ""
        self.trip_factor = None

    def _load(self):
        if self.reader != "on demand":
            return
        try:
            import torch
            import natural_model
            torch.set_num_threads(1)
            self.scale.model = natural_model.load(self.weights, train_missing=False)
        except (ImportError, OSError, RuntimeError, EOFError, ValueError, pickle.UnpicklingError):
            self.reader = "checkpoint or runtime unavailable"
        else:
            self.reader = "loaded"

    def welcome(self):
        message = "Hi, I'm Corollary. What's on your mind? Type 'help' for ideas.\n"
        if self.lessons:
            message += ("Offline experiment. Try “Brels means thinks.” Then “Zara brels Milo's "
                        "glippet might hold 8 eggs.” Ask “Why?” to see the source. "
                        "I can miss corrections and repeat an old answer.")
        else:
            message += LOCAL if self.local else "For open conversation with local Ollama, type 'local on'."
        if self.participant_binding is not None:
            message += "\n" + PARTICIPANT_WARNING
        if self.book:
            row = self.book.rates[0]
            message += (f"\nI have {len(self.book.rates)} rates from {self.book.source}. "
                        f"Try asking how many {row.resource} for {row.per} {row.item}.")
        if self.concepts:
            if self.concept_binding and self.concept_binding.load() is not None:
                message += ("\nI can try learning container names in this chat. "
                            "Check what I understood. Reset clears them.")
                if self.relation_binding and self.relation_binding.load() is not None:
                    message += "\nYou can also teach a label based on how much a container holds."
                    if self.object_binding and self.object_binding.load() is not None:
                        message += " You can describe the items out of order."
                    else:
                        message += " The object checkpoints are unavailable."
                else:
                    message += "\nRules about contents are unavailable. Check the relationship checkpoints."
            else:
                message += "\nThe concept reader is unavailable. Check PyTorch and the concept checkpoints."
        return message

    def _memory(self):
        facts = [self.identity.summary(), self.rates.summary()]
        return " ".join(filter(None, facts))

    def _preview(self, raw):
        """Shadow the current plan before routing. Never enter the session log."""
        if not self.scale.compare or not self.scenario:
            return ""
        if self.edit_status not in {"on demand", "loaded"}:
            return ""
        try:
            import rate_grammar
            if self.edit_reader is None:
                self.edit_reader = rate_grammar.load(self.edit_weights)
                self.edit_status = "loaded"
            program = self.edit_reader.read(raw)
            proposed = rate_grammar.apply(program, self.scenario.history)
        except (ImportError, OSError, RuntimeError, EOFError, ValueError, KeyError,
                TypeError, IndexError, AttributeError, pickle.UnpicklingError):
            self.edit_status = "unavailable"
            return "Tiny edit preview unavailable."
        if not program:
            return ""
        labels = {"rate": "rate × ", "span": "duration × ", "off": "rest every "}
        changes = ["undo" if role == "undo" else labels[role] + value +
                   (" days" if role == "off" else "") for role, value in program]
        reading = proposed.describe() if proposed else "I can't apply that to this plan."
        return f"Tiny edit preview only — {', '.join(changes)}. {reading}"

    def _participant_trace(self, raw):
        """Only a validated participant reading can expose its optional comparison."""
        if self.participant_binding is None or not self.scale.compare:
            return ""
        from owned import ParticipantDecision, request

        decision = self.concepts.instances.last
        if not isinstance(decision, ParticipantDecision) or decision.claim.text != raw:
            return ""
        try:
            trace = getattr(self.participant_binding.load(), "wordnet_trace", None)
            detail = trace(request(raw)) if trace else ""
        except AssertionError:
            raise
        except Exception:
            # Diagnostic plugins have the same failure boundary as reader bindings.
            return ""
        return detail if isinstance(detail, str) else ""

    def _status(self):
        lessons = ("Offline word lessons are on. I can try to distinguish who said what, "
                   "but I can miss corrections. Ask why to check my sources. " if self.lessons else "")
        if self.participant_binding is not None:
            lessons += PARTICIPANT_WARNING + " "
        tiny = (f"Tiny reader {self.reader}." if self.reader in {"loaded", "on demand"}
                else f"Rules alone for scaling ({self.reader}).")
        return (f"{lessons}I use exact arithmetic for supported rates and {len(self.scale.library)} scaling formulas. "
                f"{tiny} The scaling reader only connects changes to inputs. "
                f"Plan edit preview in compare mode ({self.edit_status}). "
                f"Word problem readers ({self.problems.status}) can misinterpret the quantities. "
                f"Offline comparison can suggest an earlier passage ({self.references.status}). "
                f"Local conversation is {'enabled' if self.local else 'off'}. "
                f"Local formula assistance is {'enabled' if self.scale.assist else 'off'}. "
                "I keep this session in memory until you reset or exit.")

    def _personal(self, raw, key):
        key = re.sub(r"^(?:(?:hey|hello|hi|so|and|well|please)[, ]+)+"
                     r"(?=who |what |do |are |can |where |how |will |have )", "", key)
        if key in {"who are you", "what are you", "what's your name", "what is your name",
                   "tell me about yourself", "introduce yourself"}:
            return Answer(INTRO)
        if key in {"help", "what can you do", "what can i ask", "how can you help me"}:
            return Answer(HELP + "\n" + self._status())
        if key in {"status", "what are you running", "how do you work", "are you an llm",
                   "what model are you", "what are your limits", "what are your limitations",
                   "are you using a model", "what model are you using", "can you make mistakes"}:
            return Answer(self._status() + " I can misread a question even when the math checks out.")
        if re.fullmatch(r"(?:(?:can|do) you (?:see|hear|track|watch) (?:me|my .+|what (?:i'm|is|i am) .+)|"
                        r"do you have access to (?:my|the) .+|"
                        r"where am i|what can you see|(?:do you know|can you tell(?: me)?) where i am)"
                        r"(?: right now| now)?", key):
            return Answer(SELF)
        if re.fullmatch(r"(?:are you (?:a )?(?:real person|person|human|alive|conscious|sentient)|"
                        r"do you have (?:a body|feelings|emotions|a family|a childhood)|"
                        r"where (?:were you born|did you grow up|do you live)|"
                        r"have you (?:ever |personally ).+|do you (?:feel|experience) .+)", key):
            return Answer("I'm software. I can reason about what you describe, "
                          "but I don't have a body or personal experiences.")
        if re.fullmatch(r"(?:(?:can|will|do) you remember .*(?:next time|next chat|tomorrow)|"
                        r"how long (?:can|will|do) you remember .+|"
                        r"do you remember (?:our|my) (?:previous|last|other) (?:chat|conversation))", key):
            return Answer("I keep information during this session. I start fresh after reset or exit.")
        if re.fullmatch(r"(?:what (?:do you (?:know|remember)(?: about me)?|have i told you"
                        r"(?: about myself)?|did i tell you|have you (?:learned|remembered) about me)"
                        r"(?: so far)?|who am i|do you remember me)", key):
            return Answer(self._memory() or "I don't have any personal details from you in this session.",
                          "I used what you've told me in this chat. I can't verify it independently.")
        if re.fullmatch(r"do you (?:still )?(?:remember|know) (?:my .+|what .+ i .+)", key) and not self._memory():
            return Answer("I don't have any personal details from you in this session.")
        if key in {"what did i just say", "what was my last message", "what did i say last"}:
            return Answer(f'You said "{self.recent[-1][0]}"' if self.recent else "This is your first message.")
        if re.fullmatch(r"(?:hey|hi|hello|good (?:morning|afternoon|evening))(?: there| corollary)?", key):
            return Answer("Hi" + (f", {self.identity.name}" if self.identity.name else "") + ". What's on your mind?")
        if re.fullmatch(r"(?:(?:hey|hi|hello)[, ]+)?(?:can|could) we (?:just )?(?:talk|chat)"
                        r"(?: for a (?:bit|while|minute))?", key):
            return Answer("Of course. What's on your mind?")
        if key in {"how are you", "how are you doing", "how's it going", "how are you today"}:
            return Answer("I'm ready to chat. How's your day going?")
        if re.fullmatch(r"(?:thanks|thank you)(?: a lot| so much| for that| corollary)?", key):
            return Answer("You're welcome.")
        return None

    def _scaling(self, text):
        s = self.scale
        if s.assist and CHANGE.search(text):
            return True
        if text in {"laws", "formulas", "what formulas do you know", "compare"} or text.startswith("call "):
            return True
        subject = re.sub(r"^(?:the |i mean |i meant )|,? please$", "", text)
        if (s.pending or s.options or s.partial or s.awaiting_withdrawal) and (
                text in s.options or text in {"yes", "y", "yeah", "correct", "that's right", "no", "n", "neither"}
                or subject in s.lexicon or subject in ALIASES):
            return True
        mentioned = self._names.search(text)
        if mentioned and (CHANGE.search(text) or re.search(
                r"\b(?:what happens|what about|how about|apply to|work for|transfer to)\b", text)):
            return True
        # Let the existing scanner recognize other supported expressions,
        # including fractional deltas, aliases and multipliers written with ×.
        if mentioned:
            try:
                _, factors = _amounts(_normalize(text))
            except (ValueError, ZeroDivisionError):
                pass
            else:
                if factors:
                    return True
        if s.last and ((EDIT.search(text) and mentioned) or UNDO.fullmatch(text) or re.fullmatch(
                r"(?:(?:actually|no|sorry|i meant|make that|change that to)[ ,]+)+"
                r"(?:double|triple|halve|quadruple|\d+(?:\.\d+)?(?:% (?:more|less)| times|x))", text)):
            return True
        if s.last and (CHANGE.search(text) or re.match(
            r"^(?:undo|scratch|retract|cancel|make that|(?:actually[, ]+)?i meant)\b", text
        )):
            return bool(re.search(r"\b(?:it|that|those|one|former|latter|them|both|"
                                  r"first|second|input|change)\b", text))
        return False

    def _calculate(self, raw, key):
        s = self.scale
        before = s.last
        if key not in {"laws", "formulas", "what formulas do you know", "compare"} and not key.startswith("call "):
            self._load()
        answer = s.reply(raw)
        if key.startswith("call "):
            self._names = self._compile_names()
        if s.last is not before:
            if s.last.output == "speed" and self.rates.scaled(1, distance_only=True):
                self.trip_factor = s.last.changes.get("distance")
            elif not re.match(r"(?:does|would|will|what about|how about)\b", key):
                self.trip_factor = None
            basis = "I applied this formula to the proposed changes with the other inputs fixed.\n" + explain(s.steps)
            return Answer(answer, basis)
        return Answer(answer, "I haven't made a new calculation on that turn.")

    def _conversation(self, raw, key):
        identity = self.identity.reply(raw)
        if identity:
            if self.identity.forgetting:
                self.recent.clear()
                self.problems.interrupt()
            return Answer(identity, "I'm using names and preferences from this session.")
        if WHY.fullmatch(key):
            return Answer(self.basis or "I don't have a calculation or source for that turn.", self.basis)
        if key in {"local on", "local off"}:
            if self.lessons:
                return Answer("This word lesson session stays offline.")
            self.local = key == "local on"
            return Answer(LOCAL if self.local else "Open conversation via Ollama is off.")
        person = self._personal(raw, key)
        if person:
            return person
        if key in {"what were we talking about", "where were we", "what were we working on"}:
            if self.problems.problem:
                return Answer(self.problems.summary())
            if self.scenario:
                return Answer(f"We were considering {self.scenario.topic}. " + self.scenario.current.describe(),
                              self.scenario.current.explain())
            last = self.scale.last
            subject = ""
            if last:
                label = plan(last) if last.changes else f"{last.output} with no changes"
                subject = f"Our last example was {label}."
            return Answer(" ".join(filter(None, (self._memory(), subject))) or "We're just getting started.")
        recall = re.fullmatch(
            r"(?:what was (?:the|our|that) (?:last )?(?:factor|multiplier|scaling result)|"
            r"how many times (?:the|its) original(?: (?P<subject>[a-z ]+?))? (?:is|was) (?:that|it))",
            key,
        )
        if recall:
            last, steps = self.scale.last, self.scale.steps
            if not last:
                return Answer("I don't have a scaling result in this chat yet.")
            subject = recall["subject"]
            if subject and subject not in {"amount", "value", "result"} and not (
                    self.scale.lexicon.get(subject) == last.output or last.output.endswith(" " + subject)):
                return Answer(f"The last scaling result I have is for {last.output}. "
                              "I need a separate example for that quantity.")
            return Answer(describe_change(steps), explain(steps))
        projection = re.fullmatch(r"(?:what (?:would|is|was)|what's|how far (?:is|would)) "
                                  r"(twice|double|triple|half) my (distance|mileage|total)(?: be)?", key)
        if projection or (self.trip_factor and key in {
                "how far would that be", "what would that mean for my distance"}):
            factor = ({"twice": 2, "double": 2, "triple": 3, "half": Fraction(1, 2)}[projection[1]]
                      if projection else self.trip_factor)
            distance = not projection or projection[2] != "total"
            result = self.rates.scaled(factor, distance_only=distance) if factor else None
            return Answer(result or "Which distance and change should I use?",
                          result or "I need a distance and a factor before I can project a total.")
        if Comparison.requested(key):
            result = self.comparison and self.comparison.answer(key, self.rates)
            if result:
                return Answer(result, self.comparison.explain())
            return Answer("I need comparable totals for both people before I can tell.")
        if not raw.rstrip("!.").endswith("?"):
            if self.comparison and re.search(rf"\bmy {self.comparison.role}\b", key):
                self.comparison = None
            try:
                other = Comparison.observe(key, self.rates)
            except (ValueError, ZeroDivisionError):
                self.comparison = None
                return Answer("I need a reported rate and duration for each person in matching units.")
            if other:
                self.comparison = other
                return Answer(other.answer(key, self.rates), other.explain())
        entry = chat_library.reply(raw)
        if entry:
            return Answer(entry, "I used the named entries in my local reference library. "
                          "For comparisons I match how each input affects its formula.")
        return None

    def _proposal(self, raw):
        result = self.candidate.reply(raw)
        if result is None:
            return None
        self.rates.interrupt()
        self.scale.interrupt()
        self.problems.interrupt()
        return Answer(*result)

    def calculation_interrupt(self):
        """Expire one-turn confirmations and edits across calculation backends."""
        self.identity.reply("")
        self.rates.interrupt()
        self.scale.interrupt()
        self.problems.interrupt()

    def remember_turn(self, raw, spoken):
        self.recent = (self.recent + [(raw, spoken)])[-4:]

    def _route(self, raw, key):
        value = self.expression(raw) if self.expression is not None else None
        if value is not None:
            self.calculation_interrupt()
            rule = ("I evaluated parentheses first, then NOT, then AND, then OR."
                    if value in ("True", "False") else
                    "I evaluated parentheses and unary signs first, then products and exact "
                    "divisions, then sums and differences.")
            return Answer(value, f"{rule} I got {value} from “{raw}”.")
        direct = self._conversation(raw, key)
        if direct:
            self.rates.interrupt()
            self.scale.interrupt()
            return direct
        reserve = getattr(self.candidate, "fallback_only", False) is True
        if self.candidate is not None and not reserve:
            proposal = self._proposal(raw)
            if proposal is not None:
                return proposal
        if self.scenario:
            change = self.scenario.reply(key)
            if change:
                self.scale.interrupt()
                self.rates.interrupt()
                return Answer(change, self.scenario.basis)
        _, before = self.rates.current()
        trip = key in {"how far would that be", "how about my distance"}
        amount = self.rates.reply("what about my distance?" if trip else raw)
        if amount:
            self.problems.interrupt()
            self.scale.interrupt()
            self.scenario = Scenario(*self.rates.projection) if self.rates.projection else None
            if self.scenario or self.rates.current()[1] is not before or not self.rates.why():
                self.trip_factor = self.comparison = None
            if self.trip_factor and key in {"what about my distance", "what about my mileage"}:
                amount = (f"The speed example used distance × {self.trip_factor}. "
                          "I kept your own trip separate. " + amount)
            return Answer(amount, self.rates.why() or "I'm going by what you told me in this chat.")
        self.rates.interrupt()
        if trip or re.fullmatch(r"(?:what about|what was|what is|what's) my (?:distance|mileage)|"
                        r"(?:how far|how many (?:miles|kilometres|kilometers|pages)) "
                        r"(?:did|have) i (?:(?:actually|really) )?\w+", key):
            self.scale.interrupt()
            if self.scenario:
                return Answer("I have a hypothetical example, but I don't have a report of what you actually did.")
            return Answer("I don't have that trip yet. What was your average rate and for how long?")
        sourced = self.source and self.source.reply(raw, self.scale.compare)
        if sourced:
            self.scale.interrupt()
            self.problems.interrupt()
            self.scenario = None
            return Answer(*sourced)
        concept = self.concepts and self.concepts.reply(raw, self.scale.compare)
        if concept:
            self.scale.interrupt()
            self.problems.interrupt()
            self.scenario = None
            return Answer(*concept)
        if self._scaling(key):
            if key not in {"compare", "laws", "formulas", "what formulas do you know"}:
                self.scenario = None
                self.problems.interrupt()
            return self._calculate(raw, key)
        self.scale.interrupt()
        if key in {"yes", "yeah", "y", "no", "nope", "n", "correct", "that's right", "neither"}:
            return Answer("I'm not waiting for confirmation. What did you have in mind?")
        word = self.problems.reply(raw, compare=self.scale.compare, local=self.local,
                                   history=self.recent, context=self._memory())
        if word:
            self.scenario = None
            return Answer(*word)
        if self.local:
            reply = local_dialogue.respond(raw, self.recent, self._memory())
            if reply:
                return Answer("Local · " + reply, "That was generated by the local language model. "
                              "I haven't verified it.")
            return Answer("I couldn't get a usable reply to that from the local model.")
        if self.scale.compare:
            suggestion = self.references.consider(self.recent, raw)
            if suggestion:
                return Answer(suggestion, "Three tiny readers agreed on the passage, person and "
                              "interpretation. I haven't verified the statement or saved it as a fact.")
        # An explicitly injected fallback reader can observe only turns
        # left unanswered by the regular offline session. No text matching.
        if reserve:
            proposal = self._proposal(raw)
            if proposal is not None:
                return proposal
        if self.lessons:
            return Answer("I'm not sure how to answer that yet.")
        return Answer("I'm not sure how to answer that yet. For open conversation, "
                      "type 'local on' if you have Ollama running.")

    def reply(self, text):
        self.references.last = None
        if self.concepts:
            self.concepts.last = None
            self.concepts.pending = None
            if self.concepts.instances:
                self.concepts.instances.last = None
                if self.concepts.instances.words is not None:
                    self.concepts.instances.words.last = None
            if self.concepts.relations:
                self.concepts.relations.last = ()
                self.concepts.relations.claim = None
        if self.source:
            self.source.last = None
        raw = text.strip()
        key = " ".join(raw.casefold().replace("’", "'").strip(" .?!").split())
        if key in {"reset", "start over", "clear", "forget everything"}:
            self.scale.reply("reset")
            self._names = self._compile_names()
            self._clear()
            return "I've cleared this chat, including your details and our examples."
        if not key or len(raw) > 600 or any(not c.isprintable() and not c.isspace() for c in raw):
            if self.source:
                self.source.active = None
            if self.concepts:
                self.concepts.active = None
            self.identity.reply("")
            self.rates.interrupt()
            self.scale.interrupt()
            self.basis = ""
            return "Please send one short message at a time."
        preview = self._preview(raw)
        answer = self._route(raw, key)
        if self.source and not WHY.fullmatch(key):
            self.source.active = self.source.last
        if self.concepts and not WHY.fullmatch(key):
            prior = self.concepts.last
            self.concepts.active = prior[1].name if prior else self.concepts.pending
        self.basis = answer.basis
        # A model's tentative interpretation cannot become its own evidence.
        spoken = "" if self.references.last else answer.text.removeprefix("Local · ")
        self.remember_turn(raw, spoken)
        # Diagnostics are display-only. Never feed lexical candidates to later readers.
        trace = self._participant_trace(raw)
        return answer.text + ("\n" + preview if preview else "") + ("\n" + trace if trace else "")
