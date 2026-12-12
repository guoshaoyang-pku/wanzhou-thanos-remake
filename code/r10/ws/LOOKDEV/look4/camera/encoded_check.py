"""Read the final edited movie at matched shot times and verify motion at actual playback rate."""
import argparse, json
from pathlib import Path
from motion import HERE, BASE, decode, measure
from assess import summary

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('movie', type=Path)
    path=parser.parse_args().movie.resolve()
    reference=json.loads((HERE/'native-motion.json').read_text())
    cases={'SHIELD-1089':(1089,1100),'SHIELD-1310':(1310,1313),'SEG3-1519':(1519,1527),
           'SEG4-1979':(1979,1994),'SEG4-2171':(2171,2180),'SEG4-2330':(2330,2341),
           'SEG4-2434':(2434,2445),'SEG5-2633':(2633,2647)}
    result={}
    for case,(first,last) in cases.items():
        result[case]={v:stats['metrics'] for v,stats in reference[case].items()}
        for version, movie in [('look3_encoded', BASE), ('delivered', path)]:
            frames=decode(movie,first,last)
            if len(frames)!=last-first+1:
                raise ValueError(f'Missing {version} frames in {case}')
            movements={first+i+1:measure(x,y) for i,(x,y) in enumerate(zip(frames,frames[1:]))}
            result[case][version]=summary(movements)
    (HERE/'encoded-motion.json').write_text(json.dumps(dict(movie=str(path),windows=result),indent=1))
    for key,stats in result.items():
        final=stats['delivered']
        print(key,'pairs',final['valid'],'speed',final['speed_med'],'accel',final['accel_p90'],
              'impact',final['speeds'].get(2332) if key=='SEG4-2330' else '')
if __name__=='__main__':main()
