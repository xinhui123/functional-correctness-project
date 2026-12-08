using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using Modding;
using UnityEngine;
using IO = Modding.ModIO;

namespace BesiegeFieldNative
{
    [Serializable] public class Command {
        public string id, action, token, machine, guid_order, target_ids, scene_signature, duration_ticks, capture_profile;
    }
    [Serializable] public class Reply {
        public string id, status, message, token, machine, reason;
        public string version = Monitor.Version;
        public string supported_capture_profile = Monitor.VisibilityProfile;
        public bool simulating, won;
        public int ticks;
    }
    [Serializable] public class Sample {
        public string kind, entity_id, phase;
        public int tick, index, block_type;
        public bool alive;
        public float t, x, y, z, qx, qy, qz, qw, speed, angular_speed;
    }
    [Serializable] public class EntityRecord {
        public string id, name;
        public int prefab;
        public float x,y,z,min_x,min_y,min_z,max_x,max_y,max_z;
    }
    [Serializable] public class Outcome {
        public string version=Monitor.Version, token, machine, reason, scene_signature, winner_teams, control_log, capture_profile;
        public bool won, complete;
        public int ticks, duration_ticks, expected_parts, samples;
        public float fixed_delta, terminal_unity_time;
    }
    [Serializable] public class ImageRecord {
        public string phase, view, path, frame, capture_profile, camera_mode, direction;
        public int tick, projected_machine_pixels, visible_machine_pixels;
        public float t;
    }
    public class Entry : ModEntryPoint {
        public override void OnLoad() {
            var go = new GameObject("BesiegeFieldMonitor");
            UnityEngine.Object.DontDestroyOnLoad(go);
            go.AddComponent<Monitor>();
        }
    }
    public class Monitor : MonoBehaviour {
        public const string Version="besiegefield-monitor-v2";
        public const string VisibilityProfile="machine-visible-v1";
        const int CaptureSize=768;
        const int MinContextPixels=625;
        static readonly Color DetailBackground=new Color(.22f,.28f,.34f,1f);
        static readonly Vector3 Overhead=new Vector3(0,1,-.001f);
        static readonly Vector3 Isometric=new Vector3(1,.8f,-1);
        string lastId, token, expectedMachine, sceneSignature, winnerTeams="", terminalReason;
        string captureProfile;
        string[] guids = new string[0], targets = new string[0];
        readonly List<string> samples=new List<string>(), events=new List<string>(), images=new List<string>();
        readonly Dictionary<string,LevelEntity> originalEntities=new Dictionary<string,LevelEntity>();
        bool armed, started, finishing, won, froze;
        int tick, durationTicks, lastSampleTick=-1, nextDuring=200;
        float nextPoll, previousScale=1, deadline, terminalTime;
        Bounds initialMachineBounds;
        bool Simulating() { return Machine.Active()!=null && Machine.Active().SimulationMachine!=null; }
        string Folder { get { return "captures/"+token; } }
        void Start() {
            IO.CreateDirectory("bridge"); IO.CreateDirectory("captures");
            Events.OnLevelWonMP += OnWon;
            Events.OnProgressAddedMP += OnProgress;
            Events.OnSimulationToggle += OnToggle;
            Debug.Log("[BesiegeFieldMonitor] Ready ("+Version+"); inactive until explicitly armed.");
        }
        void OnWon(List<MPTeam> teams) {
            if (!armed || !Simulating()) return;
            won=true; winnerTeams=String.Join(",",teams.Select(t=>t.ToString()).ToArray());
            events.Add("{\"event\":\"native_level_won\",\"tick\":"+tick+",\"teams\":\""+winnerTeams+"\"}");
            FinishSoon("native_scene_win");
        }
        void OnProgress(MPTeam team,float value) {
            if (armed && Simulating()) events.Add("{\"event\":\"native_progress\",\"tick\":"+tick+",\"team\":\""+team+"\",\"value\":"+value.ToString("R",CultureInfo.InvariantCulture)+"}");
        }
        void OnToggle(bool state) {
            if (!state && armed && started && !finishing) FinishSoon("unexpected_simulation_stop");
        }
        void FinishSoon(string reason) {
            if (finishing) return;
            terminalReason=reason; terminalTime=Time.time; finishing=true;
            if (!froze) { previousScale=Time.timeScale; Time.timeScale=0; froze=true; }
        }
        void FixedUpdate() {
            if (!armed || finishing || !Simulating()) return;
            started=true; tick++;
            if (tick%4==0 || tick>=durationTicks) TakeSamples("fixed");
            if (tick>=durationTicks) FinishSoon("horizon");
        }
        void LateUpdate() {
            if (Time.realtimeSinceStartup>=nextPoll) { nextPoll=Time.realtimeSinceStartup+.1f; ReadCommand(); }
            if (!armed) return;
            if (Time.realtimeSinceStartup>deadline && !finishing) FinishSoon("infrastructure_timeout");
            if (finishing) { Complete(); return; }
            if (started && tick>=nextDuring && tick<durationTicks) {
                try {
                    CapturePhase("during_"+nextDuring.ToString("D6"));
                } catch (Exception e) {
                    string failedToken=token;
                    Release();
                    Respond(failedToken,"error","During capture failed: "+e);
                    return;
                }
                nextDuring+=200;
            }
        }
        void Release() {
            armed=false; finishing=false;
            if (froze) { Time.timeScale=previousScale>0?previousScale:1; froze=false; }
        }
        void ReadCommand() {
            if (!IO.ExistsFile("bridge/request.json")) return;
            Command c;
            try { c=JsonUtility.FromJson<Command>(IO.ReadAllText("bridge/request.json")); } catch { return; }
            if (c==null || String.IsNullOrEmpty(c.id) || c.id==lastId) return;
            lastId=c.id;
            try {
                if(c.action=="ping") { Respond(c.id,"ready","Idle monitor available."); return; }
                if(c.action=="release") { Release(); Respond(c.id,"released","Freeze released."); return; }
                if(c.action=="reset") {
                    Release(); StatMaster.SetSimulationState(SimulationState.BuildMode);
                    Respond(c.id,"reset_requested","Requested native build state; wait until not simulating."); return;
                }
                if(c.action=="scene") {
                    CacheEntities(); IO.WriteAllText("bridge/scene.jsonl",SceneInventory());
                    Respond(c.id,"scene","Scene inventory saved."); return;
                }
                if(c.action!="arm") throw new Exception("Unknown monitor action.");
                if(armed || Simulating()) throw new Exception("Arm requires stopped physics and an idle monitor.");
                if(!String.IsNullOrEmpty(c.capture_profile) && c.capture_profile!=VisibilityProfile) throw new Exception("Unsupported capture profile.");
                if(String.IsNullOrEmpty(c.token) || !Regex.IsMatch(c.token,"^[A-Za-z0-9_]+$")) throw new Exception("Invalid capture token.");
                if(Machine.Active()==null || Machine.Active().Name!=c.machine) throw new Exception("Imported machine name does not match.");
                if(Mathf.Abs(Time.fixedDeltaTime-.01f)>.00001f || Mathf.Abs(Time.timeScale-1f)>.01f) throw new Exception("Expected 0.01 fixed delta and speed 100%.");
                int horizon; if(!Int32.TryParse(c.duration_ticks,out horizon) || horizon<100 || horizon>12000) throw new Exception("Invalid horizon.");
                CacheEntities(); ValidateScene(c.scene_signature);
                token=c.token; expectedMachine=c.machine; sceneSignature=c.scene_signature; captureProfile=c.capture_profile;
                if(IO.ExistsFile(Folder+"/before_images.jsonl")) throw new Exception("Capture token already exists.");
                guids=(c.guid_order??"").Split(new[]{','},StringSplitOptions.RemoveEmptyEntries);
                if(guids.Length<2 || guids.Length!=Machine.Active().BuildingBlocks.Count) throw new Exception("Candidate part count differs.");
                foreach(string id in guids) if(!Machine.Active().BuildingBlocks.Any(b=>b.Guid.ToString()==id)) throw new Exception("Candidate GUID not present.");
                targets=(c.target_ids??"").Split(new[]{','},StringSplitOptions.RemoveEmptyEntries);
                foreach(string id in targets) if(!originalEntities.ContainsKey(id)) throw new Exception("Required target entity missing: "+id);
                samples.Clear();events.Clear();images.Clear();
                tick=0; durationTicks=horizon; lastSampleTick=-1; nextDuring=200;
                started=false; finishing=false; won=false; winnerTeams=""; terminalReason=null;
                IO.CreateDirectory(Folder);
                initialMachineBounds=MachineBounds(); TakeSamples("initial");
                CapturePhase("before");
                IO.WriteAllText(Folder+"/before_images.jsonl",String.Join("\n",images.ToArray()));
                deadline=Time.realtimeSinceStartup+120+horizon*.05f;
                armed=true; Respond(c.id,"armed","Before views captured; waiting for simulation.");
            } catch(Exception e) { Release(); Respond(c.id,"error",e.ToString()); }
        }
        void CacheEntities() {
            originalEntities.Clear();
            foreach(LevelEntity e in UnityEngine.Object.FindObjectsOfType<LevelEntity>()) {
                if(e==null || e.isSimulating) continue;
                // Unity also returns editor helpers without a level prefab.
                var behaviour=e.EntityBehaviour;
                if(behaviour==null || behaviour.prefab==null) continue;
                string id=e.identifier.ToString(CultureInfo.InvariantCulture);
                if(!originalEntities.ContainsKey(id)) originalEntities.Add(id,e);
            }
        }
        void ValidateScene(string signature) {
            if(String.IsNullOrEmpty(signature)) throw new Exception("Missing scene signature.");
            foreach(string row in signature.Split(';')) {
                string[] f=row.Split('|');
                if(f.Length!=5) throw new Exception("Malformed scene signature.");
                if(!originalEntities.ContainsKey(f[0])) throw new Exception("Scene entity missing: "+f[0]);
                LevelEntity e=originalEntities[f[0]];
                if(e.EntityBehaviour.prefab.ID!=Int32.Parse(f[1],CultureInfo.InvariantCulture)) throw new Exception("Scene prefab mismatch: "+f[0]);
                Vector3 p=new Vector3(Single.Parse(f[2],CultureInfo.InvariantCulture),Single.Parse(f[3],CultureInfo.InvariantCulture),Single.Parse(f[4],CultureInfo.InvariantCulture));
                if((e.transform.position-p).magnitude>.02f) throw new Exception("Scene entity position differs: "+f[0]);
            }
        }
        string SceneInventory() {
            var rows=new List<string>();
            foreach(var pair in originalEntities) {
                LevelEntity e=pair.Value; Bounds b=EntityBounds(e);
                rows.Add(JsonUtility.ToJson(new EntityRecord {id=pair.Key,name=e.EntityBehaviour.prefab.name,prefab=e.EntityBehaviour.prefab.ID,
                    x=e.transform.position.x,y=e.transform.position.y,z=e.transform.position.z,
                    min_x=b.min.x,min_y=b.min.y,min_z=b.min.z,max_x=b.max.x,max_y=b.max.y,max_z=b.max.z}));
            }
            return String.Join("\n",rows.ToArray());
        }
        LevelEntity CurrentEntity(string id) {
            LevelEntity e; if(!originalEntities.TryGetValue(id,out e) || e==null) return null;
            if(Simulating()) {
                var sim=e.simEntity;
                if(sim!=null) return sim;
            }
            return e;
        }
        void TakeSamples(string phase) {
            // Terminal can share a tick with a fixed sample; phase remains explicit.
            if(phase=="fixed" && tick==lastSampleTick) return;
            lastSampleTick=tick;
            var m=Machine.Active();
            var blocks=m==null ? new List<BlockBehaviour>() : (Simulating()?m.SimulationBlocks:m.BuildingBlocks);
            for(int i=0;i<guids.Length;i++) {
                string guid=guids[i];
                var b=blocks.FirstOrDefault(v=>v!=null && (v.Guid.ToString()==guid || (v.BuildingBlock!=null && v.BuildingBlock.Guid.ToString()==guid)));
                samples.Add(SampleObject(b==null?null:b.transform,"part",i,"",b==null?-1:b.BlockID,phase,b==null || b.IsDestroyed));
            }
            foreach(string id in targets) {
                LevelEntity e=CurrentEntity(id);
                samples.Add(SampleObject(e==null?null:e.transform,"entity",-1,id,-1,phase,e==null || e.IsDestroyed));
            }
        }
        string SampleObject(Transform tr,string kind,int index,string entity,int type,string phase,bool destroyed) {
            var s=new Sample {kind=kind,index=index,entity_id=entity,block_type=type,phase=phase,tick=tick,t=tick*.01f,alive=tr!=null && !destroyed};
            if(s.alive) {
                Vector3 p=tr.position; Quaternion q=tr.rotation;
                s.x=p.x;s.y=p.y;s.z=p.z;s.qx=q.x;s.qy=q.y;s.qz=q.z;s.qw=q.w;
                foreach(var body in tr.GetComponentsInChildren<Rigidbody>()) if(body!=null) {
                    s.speed=Mathf.Max(s.speed,body.velocity.magnitude); s.angular_speed=Mathf.Max(s.angular_speed,body.angularVelocity.magnitude);
                }
            }
            return JsonUtility.ToJson(s);
        }
        void Complete() {
            try {
                TakeSamples("terminal"); CapturePhase("after");
                string control="";
                if(LuaScripting.LuaScripting.Instance!=null) control=String.Join("\n",LuaScripting.LuaScripting.Instance.printLog.Where(s=>s.Contains("BF_CONTROL "+token+" ")).ToArray());
                var outcome=new Outcome {token=token,machine=expectedMachine,reason=terminalReason,won=won,
                    complete=terminalReason=="horizon" || terminalReason=="native_scene_win",ticks=tick,duration_ticks=durationTicks,
                    expected_parts=guids.Length,samples=samples.Count,fixed_delta=Time.fixedDeltaTime,
                    terminal_unity_time=terminalTime,scene_signature=sceneSignature,winner_teams=winnerTeams,control_log=control,
                    capture_profile=captureProfile};
                IO.WriteAllText(Folder+"/samples.jsonl",String.Join("\n",samples.ToArray()));
                IO.WriteAllText(Folder+"/events.jsonl",String.Join("\n",events.ToArray()));
                IO.WriteAllText(Folder+"/images.jsonl",String.Join("\n",images.ToArray()));
                IO.WriteAllText(Folder+"/outcome.json",JsonUtility.ToJson(outcome,true));
                armed=false;finishing=false;
                Respond(token,outcome.complete?"complete":"error",terminalReason);
            } catch(Exception e) { armed=false;finishing=false;Respond(token,"error",e.ToString()); }
        }
        Bounds EntityBounds(LevelEntity e) {
            var colliders=e.GetComponentsInChildren<Collider>().Where(c=>c!=null && c.enabled).ToArray();
            if(colliders.Length==0) return new Bounds(e.transform.position,Vector3.one);
            Bounds b=colliders[0].bounds; foreach(var c in colliders.Skip(1)) b.Encapsulate(c.bounds); return b;
        }
        Bounds MachineBounds() {
            return FitBounds(MachineRenderers(),initialMachineBounds);
        }
        Renderer[] MachineRenderers() {
            var m=Machine.Active();
            if(m==null) return new Renderer[0];
            Transform tr=Simulating()?m.SimulationMachine:m.BuildingMachine;
            return tr.GetComponentsInChildren<Renderer>().Where(r=>r!=null && r.enabled && !(r is ParticleSystemRenderer)).ToArray();
        }
        static Bounds FitBounds(Renderer[] renderers,Bounds fallback) {
            if(renderers.Length==0) return fallback;
            Bounds bounds=renderers[0].bounds;
            foreach(var renderer in renderers.Skip(1)) bounds.Encapsulate(renderer.bounds);
            return bounds;
        }
        void CapturePhase(string phase) {
            if(captureProfile==VisibilityProfile) {
                CaptureVisible(phase);
            } else {
                CaptureLegacy(phase,false);
                CaptureLegacy(phase,true);
            }
        }
        void CaptureLegacy(string phase,bool scene) {
            Bounds bounds=MachineBounds();
            if(scene) foreach(string id in targets) { LevelEntity e=CurrentEntity(id);if(e!=null)bounds.Encapsulate(EntityBounds(e)); }
            Camera main=Camera.main;if(main==null)throw new Exception("No main camera.");
            var go=new GameObject("BesiegeFieldCapture");var camera=go.AddComponent<Camera>();camera.CopyFrom(main);
            camera.enabled=false;camera.orthographic=true;camera.aspect=1;camera.orthographicSize=Mathf.Max(2,bounds.extents.magnitude*1.12f);
            float distance=Mathf.Max(15,bounds.extents.magnitude*3+5);camera.nearClipPlane=.05f;camera.farClipPlane=Mathf.Max(main.farClipPlane,distance*3);
            string[] names=scene?new[]{"scene"}: (phase.StartsWith("during")?new[]{"isometric"}:new[]{"front","right","back","left","top","isometric"});
            Vector3[] dirs=scene || phase.StartsWith("during")?new[]{new Vector3(1,.8f,-1)}:new[]{new Vector3(0,.32f,-1),new Vector3(1,.32f,0),new Vector3(0,.32f,1),new Vector3(-1,.32f,0),new Vector3(0,1,-.001f),new Vector3(1,.8f,-1)};
            var texture=new RenderTexture(768,768,24);var image=new Texture2D(768,768,TextureFormat.RGB24,false);RenderTexture previous=RenderTexture.active;
            try {
                for(int i=0;i<names.Length;i++) {
                    camera.transform.position=bounds.center+dirs[i].normalized*distance;camera.transform.LookAt(bounds.center);
                    camera.targetTexture=texture;camera.Render();RenderTexture.active=texture;image.ReadPixels(new Rect(0,0,768,768),0,0);image.Apply();
                    string path=Folder+"/"+phase+"_"+names[i]+".png";IO.WriteAllBytes(path,image.EncodeToPNG());
                    images.Add(JsonUtility.ToJson(new ImageRecord {phase=phase,view=names[i],path=path,frame=scene?"machine_and_task_targets":"machine",tick=tick,t=tick*.01f}));
                }
            } finally { RenderTexture.active=previous;camera.targetTexture=null;texture.Release();Destroy(texture);Destroy(image);Destroy(go); }
        }
        void CaptureVisible(string phase) {
            var machine=MachineRenderers();
            if(phase=="before" && machine.Length==0) throw new Exception("The imported machine has no renderable parts.");
            var machineSet=new HashSet<Renderer>(machine);
            var scenery=UnityEngine.Object.FindObjectsOfType<Renderer>()
                .Where(r=>r!=null && r.enabled && !machineSet.Contains(r)).ToArray();
            Bounds detail=FitBounds(machine,initialMachineBounds);
            Bounds scene=detail;
            foreach(string id in targets) {
                LevelEntity entity=CurrentEntity(id);
                if(entity!=null) scene.Encapsulate(EntityBounds(entity));
            }
            // Follow the main assembly if detached pieces would reduce it to a few pixels.
            float radius=Mathf.Max(4,initialMachineBounds.extents.magnitude*2);
            if(Simulating() && machine.Length>1 && detail.extents.magnitude>2*radius) {
                var blocks=Machine.Active().SimulationBlocks;
                var root=blocks.FirstOrDefault(b=>b!=null && !b.IsDestroyed && b.BlockID==0);
                Vector3 anchor=root!=null?root.transform.position:
                    machine.OrderByDescending(r=>r.bounds.size.sqrMagnitude).First().bounds.center;
                detail=FitBounds(machine.Where(r=>(r.bounds.center-anchor).sqrMagnitude<=radius*radius).ToArray(),detail);
            }
            Camera main=Camera.main;
            if(main==null) throw new Exception("No main camera.");
            var go=new GameObject("BesiegeFieldVisibleCapture");
            var camera=go.AddComponent<Camera>();
            camera.CopyFrom(main);
            camera.enabled=false; camera.orthographic=true; camera.aspect=1; camera.nearClipPlane=.05f;
            var texture=new RenderTexture(CaptureSize,CaptureSize,24);
            var image=new Texture2D(CaptureSize,CaptureSize,TextureFormat.RGB24,false);
            var isolated=new Texture2D(CaptureSize,CaptureSize,TextureFormat.RGB24,false);
            RenderTexture previous=RenderTexture.active;
            camera.targetTexture=texture;
            try {
                bool during=phase.StartsWith("during");
                string[] names=during?new[]{"isometric"}:new[]{"front","right","back","left","top","isometric"};
                Vector3[] dirs=during?new[]{Isometric}:new[]{new Vector3(0,.32f,-1),new Vector3(1,.32f,0),
                    new Vector3(0,.32f,1),new Vector3(-1,.32f,0),Overhead,Isometric};
                for(int i=0;i<names.Length;i++) {
                    Orient(camera,detail,dirs[i],false);
                    WriteDetail(camera,isolated,scenery,phase,names[i],names[i],machine.Length);
                }
                if(machine.Length>0 && (
                    TryContext(camera,image,isolated,machine,scenery,scene,Overhead,phase,"top","machine_and_task_targets")
                    || TryContext(camera,image,isolated,machine,scenery,scene,Isometric,phase,"isometric","machine_and_task_targets")
                    || (scene!=detail && TryContext(camera,image,isolated,machine,scenery,detail,Overhead,phase,"top","machine_and_nearby_scene"))
                )) return;
                Orient(camera,detail,new Vector3(-1,1.15f,1),false);
                WriteDetail(camera,isolated,scenery,phase,"scene","rear_oblique",machine.Length);
            } finally {
                RenderTexture.active=previous; camera.targetTexture=null;
                texture.Release(); Destroy(texture); Destroy(image); Destroy(isolated); Destroy(go);
            }
        }
        static void Orient(Camera camera,Bounds bounds,Vector3 direction,bool context) {
            float extent=bounds.extents.magnitude;
            float distance=Mathf.Max(context?75:15,extent*3+5);
            camera.transform.position=bounds.center+direction.normalized*distance;
            camera.transform.LookAt(bounds.center);
            camera.orthographicSize=Mathf.Max(1,extent*1.12f);
            camera.farClipPlane=Mathf.Max(1000,distance*3);
        }
        static void ReadFrame(Camera camera,Texture2D image) {
            camera.Render();
            RenderTexture.active=camera.targetTexture;
            image.ReadPixels(new Rect(0,0,CaptureSize,CaptureSize),0,0);
            image.Apply(false);
        }
        static void SetRenderers(Renderer[] renderers,bool enabled) {
            foreach(var renderer in renderers) if(renderer!=null) renderer.enabled=enabled;
        }
        static void ReadIsolated(Camera camera,Texture2D image,Renderer[] scenery) {
            var clear=camera.clearFlags;
            Color background=camera.backgroundColor;
            bool fog=RenderSettings.fog;
            try {
                SetRenderers(scenery,false);
                camera.clearFlags=CameraClearFlags.Color;
                camera.backgroundColor=DetailBackground;
                RenderSettings.fog=false;
                ReadFrame(camera,image);
            } finally {
                SetRenderers(scenery,true);
                camera.clearFlags=clear;
                camera.backgroundColor=background;
                RenderSettings.fog=fog;
            }
        }
        static bool Different(Color32 a,Color32 b) {
            return Math.Abs(a.r-b.r)>12 || Math.Abs(a.g-b.g)>12 || Math.Abs(a.b-b.b)>12;
        }
        static int MachinePixels(Color32[] isolated) {
            Color32 background=isolated[0];
            int count=0;
            foreach(Color32 pixel in isolated) if(Different(pixel,background)) count++;
            return count;
        }
        void WriteDetail(Camera camera,Texture2D image,Renderer[] scenery,string phase,string view,string direction,int machineCount) {
            if(machineCount==0) {
                ReadFrame(camera,image);
                WriteVisibleImage(image,phase,view,direction,"no_machine_renderers","scene",0,0);
                return;
            }
            ReadIsolated(camera,image,scenery);
            int count=MachinePixels(image.GetPixels32());
            if(count==0) throw new Exception("Machine has renderers but no visible pixels in "+phase+" "+view+".");
            WriteVisibleImage(image,phase,view,direction,"isolated_machine","machine",count,count);
        }
        bool TryContext(Camera camera,Texture2D image,Texture2D isolated,Renderer[] machine,Renderer[] scenery,
            Bounds bounds,Vector3 direction,string phase,string angle,string frame) {
            Orient(camera,bounds,direction,true);
            ReadIsolated(camera,isolated,scenery);
            Color32[] projection=isolated.GetPixels32();
            int expected=MachinePixels(projection);
            if(expected<MinContextPixels) return false;
            try {
                SetRenderers(machine,false);
                ReadFrame(camera,image);
            } finally {
                SetRenderers(machine,true);
            }
            Color32[] withoutMachine=image.GetPixels32();
            ReadFrame(camera,image);
            Color32[] withMachine=image.GetPixels32();
            int visible=0;
            for(int i=0;i<projection.Length;i++) {
                if(Different(projection[i],projection[0]) && Different(withMachine[i],withoutMachine[i])) visible++;
            }
            if(visible<MinContextPixels || visible*5<expected*4) return false;
            WriteVisibleImage(image,phase,"scene",angle,"world_context",frame,expected,visible);
            return true;
        }
        void WriteVisibleImage(Texture2D image,string phase,string view,string direction,string mode,string frame,int projected,int visible) {
            string path=Folder+"/"+phase+"_"+view+".png";
            IO.WriteAllBytes(path,image.EncodeToPNG());
            images.Add(JsonUtility.ToJson(new ImageRecord {phase=phase,view=view,path=path,frame=frame,tick=tick,t=tick*.01f,
                capture_profile=VisibilityProfile,camera_mode=mode,direction=direction,
                projected_machine_pixels=projected,visible_machine_pixels=visible}));
        }
        void Respond(string id,string status,string message) {
            IO.WriteAllText("bridge/response.json",JsonUtility.ToJson(new Reply {id=id,status=status,message=message,token=token,machine=Machine.Active()==null?"":Machine.Active().Name,simulating=Simulating(),won=won,reason=terminalReason,ticks=tick},true));
        }
        void OnDestroy() {
            Events.OnLevelWonMP-=OnWon;Events.OnProgressAddedMP-=OnProgress;Events.OnSimulationToggle-=OnToggle;Release();
        }
    }
}
