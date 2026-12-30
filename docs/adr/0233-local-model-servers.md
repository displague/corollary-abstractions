# 0233. Use the local model that is already running

December 30, 2026.

Open conversation (`local on`) spoke only to Ollama on port 11434. The
maintainer runs LM Studio on 1234 and, when it is up, prefers Unsloth on 8888.

[`local_server.py`](../../experiments/local_server.py) now looks for Unsloth,
then LM Studio, then Ollama, and uses the first with a model ready. The first
two are asked through the standard `/v1/chat/completions` route. Ollama keeps
its own route, so older recorded runs stay comparable.

- **No forced loads.** LM Studio drops a model load when the caller stops
  waiting. On December 30 two mid-sized models were still loading after 100
  seconds. So chat uses only a loaded model and otherwise says none is loaded.
  `COROLLARY_LOCAL_MODEL` names one anyway.
- **Same checks.** Replies pass the same size, shape and wording checks.
- **Not a skill of ours.** A local model never counts towards our scores, and
  never justifies retiring one of our readers.

Unsloth was not running, so that route is tested only against a stand-in. No
LM Studio model finished loading either, so no real reply has been read yet.
Frozen experiments that recorded an Ollama model keep their fixed address.
