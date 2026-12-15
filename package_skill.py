from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import json,sys
root=Path(__file__).resolve().parent
dest=Path(sys.argv[1] if len(sys.argv)>1 else 'dist')
dest.mkdir(parents=True,exist_ok=True)
name='agent-ux-review'
files=['SKILL.md','agents/openai.yaml','references/integrations.md','references/walkthrough.md']
for plugin in [False,True]:
    out=dest/(name+('-plugin' if plugin else '')+'.zip')
    with ZipFile(out,'w',ZIP_DEFLATED) as z:
        if plugin:
            z.writestr('.codex-plugin/plugin.json',json.dumps(dict(name=name,version='0.2.0',description='Task-based product and agent UX review',skills='./skills/'),indent=2))
        for f in files:
            z.write(root/f,('skills/' if plugin else '')+name+'/'+f)
    with ZipFile(out) as z:
        assert z.testzip() is None
        for f in files:
            assert z.read(('skills/' if plugin else '')+name+'/'+f)==(root/f).read_bytes()
    print(out)
