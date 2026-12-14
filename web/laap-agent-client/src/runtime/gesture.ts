export type GestureFrame = {
  gesture: string;
  score: number;
  acceptedGesture: string | null;
  landmarks: Array<Array<{ x: number; y: number }>>;
};

type GestureCallback = (frame: GestureFrame) => void;
type StatusCallback = (message: string) => void;

const MODEL_URL = "https://storage.googleapis.com/mediapipe-models/gesture_recognizer/gesture_recognizer/float16/1/gesture_recognizer.task";
const WASM_URL = "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.22/wasm";
const ALLOWED = new Set(["Open_Palm", "Victory", "Pointing_Up"]);

export async function startGestureRecognition(
  video: HTMLVideoElement,
  onFrame: GestureCallback,
  onStatus: StatusCallback,
): Promise<() => void> {
  const { FilesetResolver, GestureRecognizer } = await import("@mediapipe/tasks-vision");
  onStatus("初始化 WebAssembly 与手势模型…");
  const vision = await FilesetResolver.forVisionTasks(WASM_URL);
  let recognizer: any;
  try {
    recognizer = await GestureRecognizer.createFromOptions(vision, {
      baseOptions: { modelAssetPath: MODEL_URL, delegate: "GPU" },
      runningMode: "VIDEO",
      numHands: 1,
      minHandDetectionConfidence: 0.55,
      minHandPresenceConfidence: 0.55,
      minTrackingConfidence: 0.5,
      cannedGesturesClassifierOptions: { scoreThreshold: 0.65 },
    });
  } catch {
    onStatus("GPU 初始化不可用，切换 CPU 推理…");
    recognizer = await GestureRecognizer.createFromOptions(vision, {
      baseOptions: { modelAssetPath: MODEL_URL, delegate: "CPU" },
      runningMode: "VIDEO",
      numHands: 1,
      minHandDetectionConfidence: 0.55,
      minHandPresenceConfidence: 0.55,
      minTrackingConfidence: 0.5,
      cannedGesturesClassifierOptions: { scoreThreshold: 0.65 },
    });
  }

  let stopped = false;
  let raf = 0;
  let lastInference = 0;
  let candidate = "";
  let candidateSince = 0;
  let lastAcceptedAt = 0;
  let lastVideoTime = -1;
  const intervalMs = 90;
  const dwellMs = 650;
  const cooldownMs = 1300;

  const tick = () => {
    if (stopped) return;
    raf = requestAnimationFrame(tick);
    if (video.readyState < HTMLMediaElement.HAVE_CURRENT_DATA || video.videoWidth === 0) return;
    const now = performance.now();
    if (now - lastInference < intervalMs || video.currentTime === lastVideoTime) return;
    lastInference = now;
    lastVideoTime = video.currentTime;
    try {
      const result = recognizer.recognizeForVideo(video, now);
      const category = result.gestures?.[0]?.[0];
      const name = category?.categoryName || "None";
      const score = Number(category?.score || 0);
      const landmarks = result.landmarks || [];
      let acceptedGesture: string | null = null;
      if (ALLOWED.has(name) && score >= 0.78) {
        if (candidate !== name) { candidate = name; candidateSince = now; }
        else if (now - candidateSince >= dwellMs && now - lastAcceptedAt >= cooldownMs) {
          acceptedGesture = name;
          lastAcceptedAt = now;
          candidateSince = now;
        }
      } else {
        candidate = "";
        candidateSince = 0;
      }
      onFrame({
        gesture: name === "None" ? "NO GESTURE" : name,
        score,
        acceptedGesture,
        landmarks: landmarks.map((hand: Array<{x:number;y:number}>) => hand.map(p => ({x:p.x,y:p.y}))),
      });
    } catch (error) {
      onStatus(error instanceof Error ? error.message : "手势推理异常");
    }
  };
  raf = requestAnimationFrame(tick);
  onStatus("MediaPipe Gesture Recognizer 已就绪");
  return () => {
    stopped = true;
    cancelAnimationFrame(raf);
    recognizer?.close?.();
  };
}
