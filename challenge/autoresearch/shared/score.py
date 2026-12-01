"""score.py GT PRED -> one JSON line from the official score_all.score_team (unchanged)."""
import json, sys
from pathlib import Path
sys.path.insert(0, "/Users/samuelfleig/Projects/01_WORK/tablesalt")
import score_all
print(json.dumps(score_all.score_team(Path(sys.argv[2]).name, Path(sys.argv[1]), Path(sys.argv[2]))))
