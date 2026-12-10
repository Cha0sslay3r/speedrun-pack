"""Build the speedrun pack (packwiz) + Prism instance zip.  Usage: python3 -I tools/build.py <version> <server address>"""
import hashlib, json, os, shutil, struct, sys, urllib.parse, zipfile
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VER, ADDR = sys.argv[1], sys.argv[2]
RAW='https://raw.githubusercontent.com/Cha0sslay3r/speedrun-pack/main'
OUT=os.path.join(R,'pack')
mods=json.load(open(os.path.join(R,'tools','client-mods.json')))
def q(v): return '"'+str(v).replace('\\','\\\\').replace('"','\\"')+'"'
def sha(p,a):
    h=hashlib.new(a); h.update(open(p,'rb').read()); return h.hexdigest()
if os.path.isdir(OUT): shutil.rmtree(OUT)
os.makedirs(os.path.join(OUT,'mods'))
index=[]
for slug,m in sorted(mods.items()):
    side='both' if slug=='simple-voice-chat' or m.get('side')=='both' else 'client'
    meta='name = %s\nfilename = %s\nside = %s\n\n[download]\nurl = %s\nhash-format = "sha512"\nhash = %s\n'%(q(slug),q(m['file']),q(side),q(m['url']),q(m['sha512']))
    meta+='\n[update.modrinth]\nmod-id = %s\nversion = %s\n'%(q(m['project']),q(m['vid']))
    n='mods/%s.pw.toml'%slug; open(os.path.join(OUT,n),'w').write(meta); index.append((n,True,False))
# overrides (configs etc.)
ov=os.path.join(R,'overrides')
for root,_,fs in os.walk(ov):
    for f in sorted(fs):
        if f.startswith('.'): continue
        p=os.path.join(root,f); rel=os.path.relpath(p,ov)
        os.makedirs(os.path.dirname(os.path.join(OUT,rel)) or OUT,exist_ok=True); shutil.copy2(p,os.path.join(OUT,rel)); index.append((rel,False,False))
# options.txt + servers.dat: written once, never overwrite a player's own
open(os.path.join(OUT,'options.txt'),'w').write('renderDistance:10\nsimulationDistance:8\n')
def nstr(s): b=s.encode(); return struct.pack('>H',len(b))+b
def tag(t,name,payload): return bytes([t])+nstr(name)+payload
srv=tag(8,'name',nstr('Speedrun Server'))+tag(8,'ip',nstr(ADDR))+tag(1,'hidden',b'\x00')+b'\x00'
open(os.path.join(OUT,'servers.dat'),'wb').write(tag(10,'',tag(9,'servers',bytes([10])+struct.pack('>i',1)+srv)+b'\x00'))
index+= [('options.txt',False,True),('servers.dat',False,True)]
L=['hash-format = "sha256"','']
for rel,meta,pres in sorted(index):
    L+=['[[files]]','file = %s'%q(rel),'hash = %s'%q(sha(os.path.join(OUT,rel),'sha256'))]
    if meta: L.append('metafile = true')
    if pres: L.append('preserve = true')
    L.append('')
open(os.path.join(OUT,'index.toml'),'w').write('\n'.join(L))
open(os.path.join(OUT,'pack.toml'),'w').write('name = "Speedrun Server"\nauthor = "Anant"\nversion = %s\npack-format = "packwiz:1.1.0"\n\n[index]\nfile = "index.toml"\nhash-format = "sha256"\nhash = %s\n\n[versions]\nminecraft = "26.3"\nfabric = "0.20.1"\n'%(q(VER),q(sha(os.path.join(OUT,'index.toml'),'sha256'))))
# Prism instance zip (same scheme as the modded pack: pre-launch packwiz-installer-bootstrap)
URL=RAW+'/pack/pack.toml'
cfg='\n'.join(['[General]','ConfigVersion=1.2','InstanceType=OneSix','name=Speedrun Server','iconKey=default',
 'notes=Updates itself every time you press Play.','OverrideMemory=true','MinMemAlloc=1024','MaxMemAlloc=4096','OverrideCommands=true',
 'PreLaunchCommand="\\"$INST_JAVA\\" -jar packwiz-installer-bootstrap.jar -g %s"'%URL,''])
pk={'components':[{'uid':'net.minecraft','version':'26.3','important':True},{'uid':'net.fabricmc.fabric-loader','version':'0.20.1'}],'formatVersion':1}
with zipfile.ZipFile(os.path.join(R,'prism','Speedrun-Server-Prism.zip'),'w',zipfile.ZIP_DEFLATED) as z:
    z.writestr('instance.cfg',cfg); z.writestr('mmc-pack.json',json.dumps(pk,indent=2))
    z.write(os.path.join(R,'tools','packwiz-installer-bootstrap.jar'),'.minecraft/packwiz-installer-bootstrap.jar')
print('pack %s: %d mods -> %s, server %s'%(VER,len(mods),OUT,ADDR))
