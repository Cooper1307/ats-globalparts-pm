"""临时自测：验证 sherpa-onnx CAM++ 模型可加载并能提取说话人嵌入。"""

import subprocess
import sys

import numpy as np
import sherpa_onnx

MP3 = r"d:\MyData\projects\02_独立站\01_录音与沟通记录\新录音_20261029134028.mp3"
MODEL = r"d:\MyData\projects\02_独立站\tools\_rare\models\campplus_zh_en_16k_advanced.onnx"
SR = 16000


def load_f32(path: str, ss: float, dur: float) -> np.ndarray:
    cmd = [
        "ffmpeg", "-v", "error",
        "-ss", str(ss), "-t", str(dur), "-i", path,
        "-ar", str(SR), "-ac", "1",
        "-f", "f32le", "-acodec", "pcm_f32le", "-",
    ]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def main() -> int:
    cfg = sherpa_onnx.SpeakerEmbeddingExtractorConfig(
        model=MODEL, num_threads=4, provider="cpu", debug=False
    )
    ext = sherpa_onnx.SpeakerEmbeddingExtractor(cfg)
    if not ext.is_ready:
        print("FAIL: extractor not ready")
        return 1
    print(f"dim={ext.dim}")

    vecs = []
    for ss in (60, 120, 180, 300):
        audio = load_f32(MP3, ss, 3.0)
        stream = ext.create_stream()
        stream.accept_waveform(SR, audio)
        stream.input_finished()
        vec = np.array(ext.compute(stream), dtype=np.float32)
        vecs.append(vec)
        print(f"  t={ss:>4}s samples={audio.size:>6} dim={vec.shape[0]} norm={np.linalg.norm(vec):.3f}")

    mat = np.vstack(vecs)
    norms = mat / np.linalg.norm(mat, axis=1, keepdims=True)
    sim = norms @ norms.T
    print("pairwise cosine similarity:")
    print(np.array2string(sim, precision=3, suppress_small=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
