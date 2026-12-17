"""Bundle the offline application in a single document for Android and browser testing."""
from pathlib import Path
import base64, json,sys
root=Path(__file__).resolve().parents[1]
a=root/'app/src/main/assets'
text=(a/'index.html').read_text(encoding='utf-8')
def encode(f):
    return 'data:image/'+f.suffix[1:]+';base64,'+base64.b64encode(f.read_bytes()).decode('ascii')
images={f.name:encode(f) for f in a.iterdir() if f.suffix in ['.png','.webp']}
text=text.replace('<link rel="stylesheet" href="style.css">','<style>'+(a/'style.css').read_text()+'</style>')
for name in ['vision','tracking','lab','app']:
    code=(a/(name+'.js')).read_text(encoding='utf-8')
    if name=='app':
        code=code.replace("a.src=url","a.src=window.ASSETS[url]||url").replace("v[0]+'.webp\"", "window.ASSETS[v[0]+'.webp']+'\"" )
        code='window.ASSETS='+json.dumps(images)+';\n'+code
    text=text.replace('<script src="'+name+'.js"></script>','<script>'+code+'</script>')
out=Path(sys.argv[1]) if len(sys.argv)>1 else root/'build/WordLens.html'
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(text,encoding='utf-8')
