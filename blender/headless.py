# Builds scenes without opening Blender's window, one process per scene:
#   blender -b --factory-startup -P blender/headless.py -- reformer
import os, sys
DIR = os.path.dirname(os.path.abspath(__file__))
for scene in sys.argv[sys.argv.index('--') + 1:]:
    space = {'DIR': DIR, 'SCENE': scene}
    exec(open(f'{DIR}/{"character" if scene == "calen" else "run"}.py').read(), space)
    print('BUILT', scene, space['result'], flush=True)
