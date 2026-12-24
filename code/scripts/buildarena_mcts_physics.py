"""Native construction, telemetry and physics adapter for the non-LLM search."""
import csv
from contextlib import chdir, redirect_stdout
import json
import os
from pathlib import Path
import shutil
import time
from uuid import uuid4

import buildarena_adaptive as native
import buildarena_tree as compiler
from besiege_machine_import import ObserverVerifiedGame
from buildarena_mcts import objective, transport_route


def prepare(run, directory, space, design, tracking_seed):
    os.environ.setdefault("MPLCONFIGDIR", str(native.ROOT/"outputs/buildarena/matplotlib"))
    directory.mkdir(parents=True, exist_ok=True)
    # A new scratch ID makes a pre-launch build safe to retry after abrupt process termination.
    mid = "mc" + uuid4().hex[:14]
    work = directory / mid
    work.mkdir()
    project = run / "machines" / f"{space.task}_{space.level}_mcts_native_0_sim"
    job = dict(id=mid, index=directory.name, machine_id=mid, category=space.task,
               level=space.level, directory=str(work), machine_project=str(project))
    native.write(work/"design.json", design)
    compiled = compiler.parse_response(json.dumps(design), space.task, space.level)
    native.bootstrap_core()
    with chdir(native.BASE), (work/"build.log").open("w", encoding="utf-8") as stream, redirect_stdout(stream):
        built = native.generation.execute_design(compiled, job, work)
    job.update(built)
    if job["status"] != "ready_for_simulation":
        # The upstream builder catches exceptions broadly. Only its explicit geometry rejections
        # are candidate failures. A filesystem, dependency or assembly bug must stop the harness.
        errors = [r.get("error", "") for r in job.get("components", [])] + [job.get("error", "")]
        rejected = any("Original geometry tool rejected operation" in e or
                       "Original assembly tool rejected operation" in e for e in errors)
        assembly_trace = work/"assembly_operations.jsonl"
        if not rejected and assembly_trace.is_file():
            # Upstream may log a rollback as an operation, then report a missing B_* anchor.
            # Attribute it to geometry only when the original operation explicitly reports an overlap.
            attempts = [json.loads(line) for line in assembly_trace.read_text(encoding="utf-8").splitlines()]
            rejected = any(row["op"] == "add_machine" and "Overlapping detected between" in row["output"]
                           for row in attempts)
        if not rejected:
            raise RuntimeError(f"Native construction error in {work}: {errors}")
        job["status"] = "invalid"
        return job
    if not job["declared_part_count_matches"]:
        raise RuntimeError(f"Compiled and exported part counts disagree in {work}")
    native.prepare_physics(run, {**job, "tracking_seed": tracking_seed}, job)
    return job


class PhysicsGame(ObserverVerifiedGame):
    def __enter__(self):
        session=super().__enter__()
        # Stopping a heavy bridge can also miss the default 50 ms toggle.
        click=self.game.click
        def held(name, *, hold=None):
            if name=="POS_START_SIMU":
                self.game.check()
                width,height=self.game.gui.size()
                from matrix_physics_console import LEVEL_POSITIONS
                x,y=LEVEL_POSITIONS[name] if name in LEVEL_POSITIONS else self.game.config.POS_START_SIMU
                self.game.gui.moveTo(int(x*width),int(y*height),_pause=False)
                time.sleep(.55)
                self.game.check(recover=False)
                hold=hold or .25
            click(name,hold=hold)
        self.game.click=held
        return session

    def confirm_start(self, job, source, timeout=8):
        """Observe the first click. Never toggle the simulation again to guess its state."""
        mid = job['id']
        started_at = time.monotonic()
        evidence = Path(job['directory'])/'simulation_start.json'
        while True:
            self.check_stop()
            self.game.check()
            reply = self.bridge.response(mid)
            if reply and reply['status']=='error':
                raise RuntimeError(reply.get('message','Observer error during launch'))
            if (source/'after.json').exists() and (source/'raw_telemetry.txt').exists():
                return
            try:
                state = self.bridge.command('ping')
            except TimeoutError:
                # Completion can replace the ping response in the same Unity frame.
                if (source/'after.json').exists() and (source/'raw_telemetry.txt').exists():
                    return
                raise
            active = str(state.get('simulating')).lower()
            elapsed = time.monotonic()-started_at
            if active=='true':
                native.write(evidence,dict(id=mid,confirmed=True,seconds=elapsed,request=state['id']))
                return
            if active!='false' or elapsed>=timeout:
                native.write(evidence,dict(id=mid,confirmed=False,seconds=elapsed,request=state.get('id'),
                                           observed=active))
                if active=='false' and hasattr(self.game,'screenshot'):
                    self.game.screenshot(evidence.with_suffix('.png'))
                raise TimeoutError(f'Besiege did not confirm simulation start for {mid}. '
                                   'The launch is recorded. No second click was sent.')
            time.sleep(.3)

    def measure(self, job, commit_launch):
        """Use the installed observer's endpoints. The search only consumes the native numerical trace."""
        self.load(job)
        if job.get('category')=='support':
            import support_bounds
            support_bounds.ensure(self,job)
        duration, mid = job["duration_seconds"], job["id"]
        token = mid + "_" + uuid4().hex[:8]
        source = self.bridge.directory.parent/"captures"/token
        armed = self.bridge.command("arm", output=token, test_id=mid, duration_ticks=100*duration,
                                    during_interval_ticks=100*duration)
        try:
            before = native.read(source/"before.json")
            if armed["status"] != "armed" or before["machine"] != job["machine_name"]:
                raise RuntimeError("Unexpected stopped machine at the telemetry start.")
            self.verify_scene(job, armed)
            # Give the editor time to restore the UI after six camera renders.
            # At low frame rates a short mouse-down may miss its entire update.
            if job.get("category") == "support":
                time.sleep(1.25)
                self.game.screenshot(Path(job["directory"])/"game_stopped.png")
            self.check_stop()
            self.game.check()
            # Persist the physical slot before the irreversible click. A crash at that boundary
            # conservatively consumes the slot. Resume first looks for this exact native trace.
            commit_launch(str(source/"raw_telemetry.txt"))
            self.game.click("POS_START_SIMU",hold=.30 if job.get("category")=="support" else .20)
            self.started = True
            start = time.monotonic()
            self.confirm_start(job,source)
            while time.monotonic() - start < 4*duration + 60:
                self.check_stop()
                self.game.check()
                reply = self.bridge.response(mid)
                if reply and reply["status"] == "error":
                    raise RuntimeError(reply.get("message", "Native observer error"))
                if ((reply and reply["status"] == "complete") or
                        (source/"raw_telemetry.txt").exists() and (source/"after.json").exists()):
                    # A status probe near completion may replace the response. The unique
                    # capture directory and machine name must still match this launch.
                    try:
                        after = native.read(source/"after.json")
                    except (PermissionError, json.JSONDecodeError):
                        time.sleep(.1)
                        continue
                    if after["machine"] != job["machine_name"]:
                        raise RuntimeError("Unexpected machine at the telemetry endpoint.")
                    self.started = False
                    self.stop_completed_simulation()
                    return
                time.sleep(.15)
            raise TimeoutError(f"Simulation started but native telemetry did not complete for {mid}. "
                               f"Inspect {source}.")
        finally:
            if self.started:
                self.game.check(recover=False)
                self.stop_completed_simulation()
                self.started = False
            else:
                self.bridge.command("release")


def score(run, job, native_raw, space):
    work = Path(job["directory"])
    raw = work/"raw_telemetry.txt"
    if not raw.exists():
        temporary = work/"raw_telemetry.pending"
        shutil.copyfile(native_raw, temporary)
        temporary.replace(raw)
    job["capture_dir"] = str(work)
    native.score_revision(run, job)
    analysis = job["analysis"]
    if (analysis["category"], analysis["level"]) != (space.task, space.level):
        raise RuntimeError("Native score is for a different task or level.")
    route = None
    if space.task == "transport":
        if space.level != "soft" and analysis["tracking_target"] != "ID_Ballast":
            raise ValueError("Native Transport telemetry is missing the required cargo target.")
        with Path(job["csv_path"]).open(encoding="utf-8", newline="") as stream:
            route = transport_route(csv.reader(stream), analysis["tracking_target"], space.level)
    return objective(space.task, space.level, analysis, job["parts"], space.limit+1, route)


def evaluate(run, directory, space, proposal, tracking_seed, game, *, skip_missing=False):
    """Replay completed receipts, recover captured runs, and never silently launch a candidate twice."""
    path = directory/"receipt.json"
    if path.is_file():
        receipt = native.read(path)
        if receipt["design_key"] != proposal.key or receipt["tracking_seed"] != tracking_seed:
            raise ValueError(f"Search replay diverged at {path}")
    else:
        job = prepare(run, directory, space, proposal.design, tracking_seed)
        receipt = dict(design_key=proposal.key, tracking_seed=tracking_seed, job=job, status=job["status"])
        native.write(path, receipt)
    if receipt["status"] in ("invalid", "scored", "unscored"):
        return receipt
    job = receipt["job"]
    if receipt["status"] == "prepared":
        def commit(raw):
            receipt.update(status="launched", native_raw=raw, launched_at=native.now())
            native.write(path, receipt)
        game().measure(job, commit)
    if receipt["status"] != "launched":
        raise ValueError(f"Unexpected receipt status in {path}")
    raw = Path(receipt["native_raw"])
    if not raw.is_file() and not (Path(job["directory"])/"raw_telemetry.txt").is_file():
        if not skip_missing:
            raise RuntimeError(f"A launch was recorded without a complete trace at {path}. "
                               "Resume after capture, or use --skip-missing to count the unscored launch.")
        receipt.update(status="unscored", reason="Missing native telemetry for a charged physics slot.")
    else:
        receipt.update(result=score(run, job, raw, space), status="scored", scored_at=native.now())
    native.write(path, receipt)
    return receipt
