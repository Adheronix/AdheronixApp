"""Install observation-only camera handoff, backing up and preserving private config."""
import argparse
import datetime
import json
import os
from pathlib import Path
import shutil
import subprocess


def service(action):
    subprocess.run(['systemctl','--user',action,'medibox'],check=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target',type=Path,default=Path.home()/'medibox')
    parser.add_argument('--motor-battery-off',action='store_true',required=True)
    args=parser.parse_args()
    source=Path(__file__).resolve().parent.parent
    target=args.target.resolve()
    if source==target: raise ValueError('Run installer from the tested staging directory')
    config_path=target/'config.json'
    config=json.loads(config_path.read_text())
    backup=Path.home()/'medibox-backups'/('before-offline-observation-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
    backup.mkdir(parents=True,mode=0o700)
    files=['config.json','medibox.py','tag_follow.py']
    for name in files:
        shutil.copy2(target/name,backup/name)
        (backup/name).chmod(0o600)
    service('stop')
    try:
        # Retire the generated disk-backed packet used in the initial bench.
        (target/'autonomy-runtime'/'camera.packet').unlink(missing_ok=True)
        for name in ('medibox.py','tag_follow.py'):
            shutil.copy2(source/name,target/name)
        shutil.copytree(source/'autonomy',target/'autonomy',dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__','*.sqlite*','reports','frames','assets','venv'))
        config['autonomy_observation']=True
        temp=config_path.with_suffix('.tmp')
        fd=os.open(temp,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
        with os.fdopen(fd,'w') as output: json.dump(config,output,indent=2)
        temp.replace(config_path)
        service('start')
        print('Observation mode installed. All driving endpoints disabled. Private backup:',backup)
    except BaseException:
        for name in files: shutil.copy2(backup/name,target/name)
        service('start')
        raise


if __name__=='__main__': main()
