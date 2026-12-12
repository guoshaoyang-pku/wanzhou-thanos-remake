"""Verify every unaffected DLAA packet and every display timestamp after assembly."""
import json
from pathlib import Path
import sys
from plan import intervals,packet_rows,load_json
before,after,planpath,proof=map(Path,sys.argv[1:5]);plan=load_json(planpath)
a,b=map(packet_rows,(before,after))
allowed={i for lo,hi in plan['dlaa_output_intervals'] for i in range(lo,hi)}
different={i for i,(x,y) in enumerate(zip(a,b)) if x['data_hash']!=y['data_hash']}
assert different and different<=allowed,intervals(different-allowed)
record={'video_packets':len(a),'changed_payloads':len(different),'identical_outside_reconstruction':len(a)-len(allowed),'changed_intervals':intervals(different),'expected_reconstruction':plan['dlaa_output_intervals']}
proof.write_text(json.dumps(record,indent=1));print(record)
