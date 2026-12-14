"""Use the unchanged local-only plan.py with this directory's frozen scene.py."""
import runpy
import scene
if __name__=='__main__':
    runpy.run_path(str(scene.CONFIG.with_name('plan.py')),run_name='__main__')
