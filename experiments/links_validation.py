"""Keep the opened correction separate from independent replication."""
import json
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import links_repeat as second
import links_score as grade


OPENED = "5797e77e544b1c2561cdeaf293c6d8722e60363b85a14c6a3d7f422446a966af"
KEYS = "45a879ea5132f96df2964981f806e851aeb2b1de5474257c83479688d575cb73"
REPEAT = dict(original="b24459772c1a28c2f84547306330d0c8097f6708727fc904deaa6d91f89155d5", typed="4b805261a95853016d1d23b56753dc35aa4dc7120a355011b580ee59c1a308af")


def run(directory):
    keys, groups = grade.labels(grade.study.schedule())

    def load(name):
        return json.loads((directory/name).read_bytes())

    earlier = grade.compare(load("links_typed.json"), grade.study.INPUT, OPENED, grade.KEYS, keys, groups)
    keys, groups = grade.labels(second.schedule(), "links_repeat_keys.json", KEYS)
    repeated = load("links_replication.json")
    for name in (*grade.study.people_fit.ARMS, "position"):
        if repeated["original"]["fresh"][name] != repeated["typed"]["fresh"][name]:
            raise ValueError("Changed control")
    results = {method: grade.compare(repeated[method], second.INPUT, pin, KEYS, keys, groups)
               for method, pin in REPEAT.items()}
    return dict(opened=earlier, replication=results)


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1])), sort_keys=True, allow_nan=False, indent=2))
