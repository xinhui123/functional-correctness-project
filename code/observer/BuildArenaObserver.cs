// Observation-only local bridge using approved ModIO and Unity serialization.
using System;
using System.Linq;
using System.Collections.Generic;
using Modding;
using UnityEngine;
using GameIO = Modding.ModIO;

namespace BuildArenaObservation
{
    [Serializable] public class Command { public string id, action, output, test_id, duration_ticks, during_interval_ticks; }
    [Serializable] public class ImageInfo { public string view, path, camera_position, orthographic_size; }
    [Serializable] public class CaptureInfo {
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
                if (command.action == "ping") { Reply(command.id,"ready",Version,null); return; }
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
            Save(new ReplyInfo {id=id,status=status,version=Version,simulating=Simulating().ToString(),message=message,capture=capture},"bridge/response.json");
        }
        // This old Unity runtime omits custom nested mod types. Serialize each
        // primitive-only image record independently, retaining standard JSON.
        static void Save(CaptureInfo data,string path) {
            ImageInfo[] images = data.images; data.images = null;
            string json = JsonUtility.ToJson(data,true); data.images = images;
            int end = json.LastIndexOf('}');
            string records = String.Join(",",images.Select(i => JsonUtility.ToJson(i)).ToArray());
            GameIO.WriteAllText(path,json.Substring(0,end).TrimEnd()+",\n\"images\":["+records+"]\n}");
        }
        static void Save(object data,string path) { GameIO.WriteAllText(path,JsonUtility.ToJson(data,true)); }
        void OnDestroy() { if (froze) Time.timeScale=previousScale>0?previousScale:1; }
    }
}
