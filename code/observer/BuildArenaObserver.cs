// Local observations and an opt-in, stopped-only benchmark scene selector.
using System;
using System.Linq;
using System.Collections.Generic;
using Modding;
using UnityEngine;
using GameIO = Modding.ModIO;

namespace BuildArenaObservation
{
    [Serializable] public class Command { public string id, action, output, test_id, duration_ticks, during_interval_ticks, destination, ticket; }
    [Serializable] public class SceneInfo {
        public string entities, game_version, water_strengths;
        public string name, machine;
        public bool editor, ready, dirty, gravity_off, invincible, infinite_ammo, infinite_fuel, explosive, fire_off;
        public float fixed_delta, time_scale, slider, gravity_y;
        public int build_index;
    }
    [Serializable] public class ImageInfo { public string view, path, camera_position, orthographic_size; }
    [Serializable] public class CaptureInfo {
        [NonSerialized] public SceneInfo scene;
        public string phase, version, coordinate_system, machine, simulating, unity_time;
        public string bounds_center, bounds_size, freeze_source, physics_capture;
        public string observation_clock;
        public int requested_tick, observer_tick;
        public ImageInfo[] images;
    }
    [Serializable] public class DuringRecord {
        public int requested_tick, observer_tick;
        public string metadata, status, error;
    }
    [Serializable] public class DuringIndex {
        public string version, observation_clock;
        public int ticks_per_second, duration_ticks, interval_ticks;
        public bool complete;
    }
    [Serializable] public class ReplyInfo {
        [NonSerialized] public SceneInfo scene;
        public string id, status, version, simulating, message;
        public CaptureInfo capture;
    }
    public class Entry : ModEntryPoint
    {
        public override void OnLoad() {
            var go = new GameObject("BuildArenaObserver");
            UnityEngine.Object.DontDestroyOnLoad(go);
            go.AddComponent<Observer>();
        }
    }
    public class Observer : MonoBehaviour
    {
        string output, armedId, lastRequest;
        string sceneTicket;
        float sceneExpiry;
        float nextPoll, previousScale = 1, deadline;
        bool waiting, froze;
        int observerTick, nextDuringTick, durationTicks, intervalTicks;
        readonly List<DuringRecord> during = new List<DuringRecord>();
        public const string Version = "buildarena-observer-v2";
        const string Clock = "Observer FixedUpdate ticks / 100; rendered in LateUpdate. May differ from Lua by callback ordering and a rendered-frame delay.";
        void Start() {
            GameIO.CreateDirectory("bridge"); GameIO.CreateDirectory("captures");
            Debug.Log("[BuildArenaObserver] Ready in supported ModIO sandbox.");
        }
        bool Simulating() { return Machine.Active() != null && Machine.Active().SimulationMachine != null; }
        SceneInfo SceneState() {
            var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            var machine = Machine.Active();
            return new SceneInfo {
                name=scene.name, build_index=scene.buildIndex, editor=StatMaster.IsLevelEditorOnly,
                game_version=VersionNumber.GetVersionString(),
                water_strengths=machine==null || Simulating() ? "" : WaterStrengths(machine),
                dirty=LevelEditor.Instance!=null && LevelEditor.Instance.isDirty,
                ready=machine!=null && machine.BuildingMachine!=null && Camera.main!=null,
                machine=machine==null ? "" : machine.Name, fixed_delta=Time.fixedDeltaTime,
                time_scale=Time.timeScale, slider=TimeSlider.Instance==null ? -1 : TimeSlider.Instance.delegateTimeScale,
                entities=StatMaster.IsLevelEditorOnly && !Simulating() ? EditorEntities() : "",
                gravity_y=Physics.gravity.y, gravity_off=StatMaster.GodTools.GravityDisabled,
                invincible=StatMaster.GodTools.UnbreakableMode, infinite_ammo=StatMaster.GodTools.InfiniteAmmoMode,
                infinite_fuel=StatMaster.GodTools.InfiniteFuel, explosive=StatMaster.GodTools.ExplodingCannonballs,
                fire_off=StatMaster.GodTools.DisableFire
            };
        }
        static string WaterStrengths(Machine machine) {
            if (machine.BuildingBlocks==null) return "";
            var values = new List<string>();
            foreach (BlockBehaviour block in machine.BuildingBlocks) {
                var cannon=block as WaterCannonController;
                if (cannon!=null && cannon.StrengthSlider!=null)
                    values.Add(cannon.StrengthSlider.Value.ToString("R",System.Globalization.CultureInfo.InvariantCulture));
            }
            return String.Join(",",values.ToArray());
        }
        static string EditorEntities() {
            var rows = new List<string>();
            foreach (LevelEntity e in UnityEngine.Object.FindObjectsOfType<LevelEntity>()) {
                if (e==null || e.isSimulating || e.EntityBehaviour==null || e.EntityBehaviour.prefab==null) continue;
                Vector3 p=e.transform.position;
                rows.Add(String.Format(System.Globalization.CultureInfo.InvariantCulture,
                    "{0}|{1}|{2:R}|{3:R}|{4:R}", e.identifier, e.EntityBehaviour.prefab.ID,p.x,p.y,p.z));
            }
            return String.Join(";",rows.ToArray());
        }
        // Use the same local entry points as GoToLevel and StartLevelEditor.
        // A fresh ping is required so a saved request cannot navigate on startup.
        void SwitchScene(Command command, bool recent) {
            var state=SceneState();
            bool barren=state.name=="BARREN EXPANSE" && !state.editor;
            bool editor=state.name=="MasterSceneMultiplayer" && state.editor;
            bool title=state.name=="TITLE SCREEN" && !state.editor && Machine.Active()==null;
            if (!recent || waiting || froze || Simulating() || !(state.ready || title) || state.dirty)
                throw new Exception("Scene switch requires a fresh stopped session with no unsaved level edits.");
            string[] args;
            if ((editor || title) && command.destination=="barren_expanse")
                args=new string[]{"+load_level","BARREN EXPANSE"};
            else if ((barren || title) && command.destination=="editor")
                args=new string[]{"+dedicated","3","+leveleditor_only"};
            else throw new Exception("Only local Editor and Barren Expanse transitions are supported.");
            Reply(command.id,"switching",command.destination,null);
            BesiegeEntryPoint.CreateEntryPoint(new Arguments(args));
        }
        void FixedUpdate() {
            if (waiting && Simulating()) observerTick++;
        }
        void LateUpdate() {
            if (Time.realtimeSinceStartup >= nextPoll) {
                nextPoll = Time.realtimeSinceStartup + .1f; ReadCommand();
            }
            if (!waiting) return;
            if (Time.realtimeSinceStartup > deadline) {
                waiting = false; Reply(armedId, "error", "Matching telemetry timed out.", null); return;
            }
            if (!Simulating()) return;
            try {
                string begin = "MATRIX_BEGIN " + armedId, end = "MATRIX_END " + armedId;
                string raw = LuaScripting.LuaScripting.Instance.printLog.ToArray().FirstOrDefault(s => s.Contains(begin) && s.Contains(end));
                if (raw == null) { CaptureDuringIfDue(); return; }
                // Only intervene after original scored telemetry is complete. Engine
                // scheduling can add fixed ticks before this LateUpdate; record it.
                previousScale = Time.timeScale; Time.timeScale = 0; froze = true; waiting = false;
                FinishDuringIndex();
                GameIO.WriteAllText(output + "/raw_telemetry.txt", raw);
                var capture = Capture("after");
                capture.freeze_source = "complete Lua marker observed in LateUpdate";
                capture.physics_capture = "Post-horizon frozen state; score uses original CSV only.";
                Save(capture, output + "/after.json");
                Reply(armedId, "complete", "Telemetry and frozen post-test views saved.", capture);
            } catch (Exception e) { waiting = false; Reply(armedId, "error", e.ToString(), null); }
        }
        bool ValidToken(string token) {
            return !String.IsNullOrEmpty(token) && !token.Any(c => !Char.IsLetterOrDigit(c) && c != '_');
        }
        void SaveDuringIndex(bool complete) {
            var index = new DuringIndex { version=Version, observation_clock=Clock, ticks_per_second=100,
                duration_ticks=durationTicks, interval_ticks=intervalTicks, complete=complete };
            string json=JsonUtility.ToJson(index,true);
            string records=String.Join(",",during.Select(r => JsonUtility.ToJson(r)).ToArray());
            GameIO.WriteAllText(output+"/during.json",json.Substring(0,json.LastIndexOf('}')).TrimEnd()+",\n\"captures\":["+records+"]\n}");
        }
        void MissDuring(string reason) {
            during.Add(new DuringRecord {requested_tick=nextDuringTick,observer_tick=observerTick,
                metadata="",status="missed",error=reason});
            nextDuringTick+=intervalTicks;
        }
        void CaptureDuringIfDue() {
            if (nextDuringTick >= durationTicks || observerTick < nextDuringTick) return;
            if (observerTick >= durationTicks) { FinishDuringIndex(); return; }
            // If rendering fell behind, never label one late scene as several
            // distinct past states. Mark older checkpoints as missed instead.
            while (nextDuringTick+intervalTicks <= observerTick && nextDuringTick+intervalTicks < durationTicks)
                MissDuring("No rendered frame before the following checkpoint.");
            string stem="during_"+nextDuringTick.ToString("D6");
            var record=new DuringRecord {requested_tick=nextDuringTick,observer_tick=observerTick,
                metadata=stem+".json",status="captured",error=""};
            try {
                // No timescale change, key input or main-camera movement.
                // All six renders run synchronously in this same LateUpdate.
                var capture=Capture("during",stem,nextDuringTick);
                capture.physics_capture="Live in-simulation observation; no pause or rewind. Rendering and encoding add wall-clock overhead.";
                Save(capture,output+"/"+stem+".json");
            } catch (Exception e) {
                record.status="error"; record.error=e.ToString(); record.metadata="";
            }
            during.Add(record); nextDuringTick+=intervalTicks;
            SaveDuringIndex(false);
        }
        void FinishDuringIndex() {
            while (nextDuringTick < durationTicks) MissDuring("Scored horizon completed before a live checkpoint could be rendered.");
            SaveDuringIndex(true);
        }
        void ReadCommand() {
            if (!GameIO.ExistsFile("bridge/request.json")) return;
            Command command;
            try { command = JsonUtility.FromJson<Command>(GameIO.ReadAllText("bridge/request.json")); } catch { return; }
            if (command == null || String.IsNullOrEmpty(command.id) || command.id == lastRequest) return;
            lastRequest = command.id;
            try {
                bool recent=sceneTicket!=null && sceneTicket==command.ticket && Time.realtimeSinceStartup < sceneExpiry;
                sceneTicket=null;
                if (command.action == "ping") {
                    sceneTicket=command.id; sceneExpiry=Time.realtimeSinceStartup+5;
                    Reply(command.id,"ready",Version,null); return;
                }
                if (command.action == "switch_scene") { SwitchScene(command,recent); return; }
                if (command.action == "release") {
                    waiting = false;
                    if (froze) Time.timeScale = previousScale > 0 ? previousScale : 1;
                    froze = false; Reply(command.id,"released","Observation freeze released.",null); return;
                }
                if (command.action != "arm" && command.action != "snapshot") throw new Exception("Unknown command.");
                if (waiting || Simulating() || froze) throw new Exception("Start observation from stopped, unarmed build mode.");
                if (!ValidToken(command.output)) throw new Exception("Invalid capture token; no arbitrary paths accepted.");
                output = "captures/" + command.output; GameIO.CreateDirectory(output);
                if (GameIO.ExistsFile(output + "/before.json")) throw new Exception("Existing captures preserved; use a fresh token.");
                observerTick=0; durationTicks=0; intervalTicks=500; during.Clear();
                if (command.action == "arm") {
                    if (!Int32.TryParse(command.duration_ticks,out durationTicks) || durationTicks < 100 || durationTicks > 12000)
                        throw new Exception("Invalid scoring duration ticks.");
                    if (!Int32.TryParse(command.during_interval_ticks,out intervalTicks) || intervalTicks < 100 || intervalTicks > 12000)
                        throw new Exception("Invalid during-capture interval ticks.");
                }
                nextDuringTick=intervalTicks;
                var capture = Capture("before"); Save(capture, output + "/before.json");
                if (command.action == "snapshot") { Reply(command.id,"complete","Stopped-state views saved; no simulation started.",capture); return; }
                if (!ValidToken(command.test_id)) throw new Exception("Invalid telemetry ID.");
                armedId = command.test_id;
                if (LuaScripting.LuaScripting.Instance.printLog.Any(s => s.Contains("MATRIX_BEGIN " + armedId))) throw new Exception("Stale telemetry; load a unique prepared machine.");
                SaveDuringIndex(false);
                waiting = true; deadline = Time.realtimeSinceStartup + 240;
                Reply(command.id,"armed","Before views saved; waiting for matching telemetry.",capture);
            } catch (Exception e) { Reply(command.id,"error",e.ToString(),null); }
        }
        CaptureInfo Capture(string phase, string stem=null, int requestedTick=0) {
            if (Machine.Active() == null) throw new Exception("No active machine.");
            Transform parent = Simulating() ? Machine.Active().SimulationMachine.transform : Machine.Active().BuildingMachine.transform;
            Renderer[] renderers = Simulating()
                ? Machine.Active().SimulationBlocks.Where(b => b != null).SelectMany(b => b.GetComponentsInChildren<Renderer>()).ToArray()
                : parent.GetComponentsInChildren<Renderer>();
            renderers = renderers.Where(r => r != null && r.enabled && !(r is ParticleSystemRenderer)).ToArray();
            if (renderers.Length == 0) throw new Exception("No machine renderers for framing.");
            Bounds bounds = renderers[0].bounds;
            foreach (Renderer r in renderers.Skip(1)) bounds.Encapsulate(r.bounds);
            if (bounds.extents.magnitude > 5000 || float.IsNaN(bounds.extents.magnitude)) throw new Exception("Invalid scene bounds.");
            Camera source = Camera.main;
            if (source == null) throw new Exception("No main camera.");
            var go = new GameObject("BuildArenaCaptureCamera"); var camera = go.AddComponent<Camera>();
            camera.CopyFrom(source); camera.enabled = false; camera.orthographic = true; camera.aspect = 1;
            camera.orthographicSize = Mathf.Max(2,bounds.extents.magnitude * 1.12f);
            camera.nearClipPlane = .05f;
            float distance = Mathf.Max(15,bounds.extents.magnitude * 3 + 5);
            camera.farClipPlane = Mathf.Max(source.farClipPlane,distance * 3);
            string[] names = {"front","right","back","left","top","isometric"};
            Vector3[] directions = {new Vector3(0,.32f,-1),new Vector3(1,.32f,0),new Vector3(0,.32f,1),new Vector3(-1,.32f,0),new Vector3(0,1,-.001f),new Vector3(1,.8f,-1)};
            var capture = new CaptureInfo {
                scene=SceneState(),
                phase=phase,version=Version,coordinate_system="Unity Y up; construction API Z up",machine=Machine.Active().Name,
                observation_clock=Clock,requested_tick=requestedTick,observer_tick=observerTick,
                simulating=Simulating().ToString(),unity_time=Time.time.ToString("R",System.Globalization.CultureInfo.InvariantCulture),
                bounds_center=bounds.center.ToString("F4"),bounds_size=bounds.size.ToString("F4"),images=new ImageInfo[6]
            };
            var texture = new RenderTexture(768,768,24); var image = new Texture2D(768,768,TextureFormat.RGB24,false);
            RenderTexture previous = RenderTexture.active;
            try {
                for (int i=0;i<names.Length;i++) {
                    camera.transform.position=bounds.center+directions[i].normalized*distance; camera.transform.LookAt(bounds.center);
                    camera.targetTexture=texture; camera.Render(); RenderTexture.active=texture;
                    image.ReadPixels(new Rect(0,0,768,768),0,0); image.Apply();
                    string path=output+"/"+(stem??phase)+"_"+names[i]+".png"; GameIO.WriteAllBytes(path,image.EncodeToPNG());
                    capture.images[i]=new ImageInfo {view=names[i],path=path,camera_position=camera.transform.position.ToString("F4"),
                        orthographic_size=camera.orthographicSize.ToString("R",System.Globalization.CultureInfo.InvariantCulture)};
                }
            } finally {
                RenderTexture.active=previous; camera.targetTexture=null; texture.Release(); Destroy(texture); Destroy(image); Destroy(go);
            }
            return capture;
        }
        void Reply(string id,string status,string message,CaptureInfo capture) {
            var reply=new ReplyInfo {id=id,status=status,version=Version,simulating=Simulating().ToString(),
                message=message,capture=capture,scene=SceneState()};
            GameIO.WriteAllText("bridge/response.json",WithScene(JsonUtility.ToJson(reply,true),reply.scene));
        }
        // Unity omits nested mod records in this build. Serialize the primitive
        // fields of SceneInfo at the root and append the object exactly once.
        static string WithScene(string json,SceneInfo scene) {
            int end=json.LastIndexOf('}');
            return json.Substring(0,end).TrimEnd()+",\n\"scene\":"+JsonUtility.ToJson(scene)+"\n}";
        }
        // This old Unity runtime omits custom nested mod types. Serialize each
        // primitive-only image record independently, retaining standard JSON.
        static void Save(CaptureInfo data,string path) {
            ImageInfo[] images = data.images; data.images = null;
            string json = WithScene(JsonUtility.ToJson(data,true),data.scene); data.images = images;
            int end = json.LastIndexOf('}');
            string records = String.Join(",",images.Select(i => JsonUtility.ToJson(i)).ToArray());
            GameIO.WriteAllText(path,json.Substring(0,end).TrimEnd()+",\n\"images\":["+records+"]\n}");
        }
        static void Save(object data,string path) { GameIO.WriteAllText(path,JsonUtility.ToJson(data,true)); }
        void OnDestroy() { if (froze) Time.timeScale=previousScale>0?previousScale:1; }
    }
}
