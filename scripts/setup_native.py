"""Create a project-owned native Windows PostgreSQL/PostGIS instance."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import urllib.request
import zipfile
import psycopg
from psycopg.conninfo import conninfo_to_dict,make_conninfo
from dotenv import dotenv_values

ROOT=Path(__file__).resolve().parents[1]
RUNTIME=ROOT/'.runtime'
PG=RUNTIME/'pgsql'
DATA=RUNTIME/'pgdata'
CREATE_NO_WINDOW=getattr(subprocess,'CREATE_NO_WINDOW',0)

def download(url,target):
    target.parent.mkdir(parents=True,exist_ok=True)
    with urllib.request.urlopen(url,timeout=90) as source,target.open('wb') as dest:
        shutil.copyfileobj(source,dest)

def command(args):
    subprocess.run([str(x) for x in args],check=True,creationflags=CREATE_NO_WINDOW)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--postgres-home',default=r'C:\Program Files\PostgreSQL\18')
    args=parser.parse_args()
    RUNTIME.mkdir(exist_ok=True)
    if not (PG/'bin/postgres.exe').exists():
        source=Path(args.postgres_home)
        if not (source/'bin/postgres.exe').exists():
            raise RuntimeError('Install PostgreSQL 18 or supply --postgres-home. This setup does not modify that installation.')
        for folder in ['bin','lib','share']:
            shutil.copytree(source/folder,PG/folder,dirs_exist_ok=True)
    if not (PG/'lib/postgis-3.dll').exists():
        base='https://ftp2.osuosl.org/pub/osgeo/download/postgis/windows/pg18/'
        name='postgis-bundle-pg18-3.7.0x64.zip'
        archive=RUNTIME/'postgis.zip'
        download(base+name,archive)
        checksum=urllib.request.urlopen(base+name+'.md5',timeout=30).read().decode()
        if hashlib.md5(archive.read_bytes()).hexdigest() not in checksum.lower():
            raise RuntimeError('PostGIS vendor checksum did not match.')
        with zipfile.ZipFile(archive) as z:z.extractall(RUNTIME/'postgis-download')
        bundle=RUNTIME/'postgis-download/postgis-bundle-pg18-3.7.0x64'
        for folder in ['bin','lib','share']:
            if (bundle/folder).exists():shutil.copytree(bundle/folder,PG/folder,dirs_exist_ok=True)
        # The root libcurl in this bundle needs DLLs it does not ship.
        # Its GUI copy is self-contained with the same public libcurl ABI.
        shutil.copy2(bundle/'bin/postgisgui/libcurl.dll',PG/'bin/libcurl.dll')
    env=ROOT/'.env'
    if not env.exists():
        admin,reader=secrets.token_urlsafe(24),secrets.token_urlsafe(24)
        env.write_text(f'ADMIN_DSN=postgresql://geo_admin:{admin}@127.0.0.1:55433/geoai\nREAD_DSN=postgresql://geo_reader:{reader}@127.0.0.1:55433/geoai\nOLLAMA_MODEL=llama3.2:3b\nOLLAMA_HOST=http://127.0.0.1:11434\n',encoding='utf8')
    config=dotenv_values(env)
    if not (DATA/'PG_VERSION').exists():
        password_file=RUNTIME/'admin.pw'
        password_file.write_text(conninfo_to_dict(config['ADMIN_DSN'])['password'],encoding='utf8')
        command([PG/'bin/initdb.exe','-D',DATA,'-U','geo_admin','--pwfile',password_file,'-A','scram-sha-256','-E','UTF8','--locale=C'])
        with (DATA/'postgresql.conf').open('a') as f:
            f.write("\nlisten_addresses='127.0.0.1'\nport=55433\nmax_connections=20\nshared_buffers='128MB'\n")
    status=subprocess.run([str(PG/'bin/pg_ctl.exe'),'-D',str(DATA),'status'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=CREATE_NO_WINDOW)
    if status.returncode:
        with (RUNTIME/'pg_ctl.log').open('a') as log:
            subprocess.run([str(PG/'bin/pg_ctl.exe'),'-D',str(DATA),'-l',str(RUNTIME/'postgres.log'),'-w','start'],stdout=log,stderr=log,check=True,creationflags=CREATE_NO_WINDOW)
    with psycopg.connect(make_conninfo(config['ADMIN_DSN'],dbname='postgres'),autocommit=True,connect_timeout=5) as db:
        if not db.execute("SELECT 1 FROM pg_database WHERE datname='geoai'").fetchone():db.execute('CREATE DATABASE geoai')
    with psycopg.connect(config['ADMIN_DSN'],connect_timeout=5) as db:
        if not db.execute("SELECT to_regclass('public.airports')").fetchone()[0]:
            sql=(ROOT/'sql/init.sql').read_text(encoding='utf-8-sig')
            sql=sql.replace('local_reader_change_me',conninfo_to_dict(config['READ_DSN'])['password'])
            db.execute(sql)
        count=db.execute('SELECT count(*) FROM airports').fetchone()[0]
        print('PostGIS:',db.execute('SELECT PostGIS_Version()').fetchone()[0])
    csv=ROOT/'data/airports.csv'
    if not csv.exists():download('https://ourairports.com/data/airports.csv',csv)
    if count==0:
        command([os.sys.executable,ROOT/'ingest.py'])
    (RUNTIME/'launcher.json').write_text(json.dumps({'python':os.sys.executable},indent=2),encoding='utf8')
    print('Native setup complete. Run Start.ps1.')

if __name__=='__main__':main()
