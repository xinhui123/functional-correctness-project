"""Require the authored Support bounds setting in the stopped game, before the launch receipt."""
from pathlib import Path
from xml.etree import ElementTree as ET
import time

import benchmark_scenes as scenes


def selected(image):
    """Recognize the 1080p editor Free Build button. Never click based on the level name alone."""
    if image.size!=(1920,1080):
        raise RuntimeError('The Support Free Build control is calibrated for the 1920 x 1080 editor only.')
    rgb=image.convert('RGB')
    swatches=[rgb.getpixel(q) for q in ((1426,10),(1427,74),(1487,10),(1485,74))]
    lit=all(r>175 and g<85 and b<125 and r>2*b for r,g,b in swatches)
    idle=all(max(c)<105 and max(c)-min(c)<40 for c in swatches)
    # Check the dotted white cube and the neighboring information button.
    def white(box):
        pixels=rgb.load()
        x0,y0,x1,y1=box
        return sum(min(pixels[x,y])>200 for x in range(x0,x1) for y in range(y0,y1))
    if (not (lit or idle) or not 50<=white((1434,22,1479,66))<=550 or
            not 80<=white((1515,23,1554,66))<=580):
        raise RuntimeError('Cannot verify the editor Free Build and information controls. No click sent.')
    return lit


def visible(window,evidence=None):
    """A slow level redraw can briefly hide the icons. Only retry observation."""
    for i in range(8):
        window.check(recover=False)
        frame=window.gui.screenshot()
        try:
            value=selected(frame)
        except RuntimeError:
            if i==7 or frame.size!=(1920,1080):
                raise
            time.sleep(.45)
            continue
        if evidence is not None:
            frame.save(evidence)
        return value


def request(window,enabled,*,evidence=None):
    before=visible(window)
    if before!=enabled:
        window.gui.moveTo(1456,44)
        time.sleep(.45)
        window.check(recover=False)
        if selected(window.gui.screenshot())!=before:
            raise RuntimeError('Build bounds changed before action.')
        window.held_click(1456,44)
        time.sleep(.8)
        window.gui.moveTo(1301,43)
        time.sleep(.4)
    if visible(window,evidence)!=enabled:
        raise RuntimeError('Could not verify the requested Free Build state. No simulation started.')
    return before


def ensure(session,job):
    if job.get('category')!='support':
        return
    env=scenes.check_job(job)
    if env not in scenes.SUPPORT:
        raise RuntimeError('Unknown Support level')
    asset=scenes.asset(env,session.game.config.GAME_ROOT)
    bounds=ET.parse(asset).find('./LevelSettings/DisableBounds')
    if bounds is None or bounds.get('Enabled')!='True' or bounds.get('Locked')!='True':
        raise RuntimeError('Only the authored Support levels with DisableBounds locked on are supported.')
    def stopped():
        session.check_stop()
        pong=session.bridge.command('ping')
        scene=scenes.state(pong)
        if str(pong['simulating']).lower()!='false' or not scene['ready'] or scene['dirty']:
            raise RuntimeError('Expected the stopped saved Support machine.')
        return session.verify_scene(job,pong)
    initial=stopped()
    if initial['observed']['game_version']!='1.90-25333':
        raise RuntimeError('Uncalibrated game version for Support bounds.')
    before=request(session.game,True,evidence=Path(job['directory'])/'verified_bounds.png')
    final=stopped()
    job['support_bounds']=dict(authored_disabled=True,enabled_before=before,enabled_after=True,
                               scene_request=final['request'],blv_sha256=final['blv_sha256'])
