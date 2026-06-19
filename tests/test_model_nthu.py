"""
test_model_nthu.py
==================
Test de modelo con frames del NTHU Driver Drowsiness Dataset.

Estructura esperada:
    tests/videos/
        drowsy/
            001_glasses_0001.jpg
            001_noglasses_0001.jpg
            002_glasses_0001.jpg
            ...
        notdrowsy/
            001_glasses_0001.jpg
            ...

Cada combinación (label / numero_video / lentes) se trata como una secuencia
separada y se reporta individualmente.

Uso:
    # Desde la raíz del proyecto:
    python tests/test_model_nthu.py

    # Opciones:
    python tests/test_model_nthu.py --videos_dir tests/videos
    python tests/test_model_nthu.py --device /dev/video10 --fps 25
    python tests/test_model_nthu.py --dry_run          # sin pyvirtualcam
    python tests/test_model_nthu.py --frame_skip 2     # 1 de cada 2 frames

Requisitos del sistema (solo si no usás --dry_run):
    sudo modprobe v4l2loopback devices=1 video_nr=10 card_label="VirtualCam" exclusive_caps=1
    pip install pyvirtualcam
"""

import sys
import os
import re
import json
import time
import logging
import argparse
from pathlib import Path
from datetime import datetime
from collections import defaultdict

import cv2

# --------------------------------------------------------------------------- #
# Logging — consola + archivo en tests/logs/                                  #
# --------------------------------------------------------------------------- #

LOG_DIR = Path(__file__).parent / "logs"
LOG_DIR.mkdir(exist_ok=True)

RUN_TS  = datetime.now().strftime("%Y%m%d_%H%M%S")
LOG_FILE = LOG_DIR / f"test_model_nthu_{RUN_TS}.log"

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger("test_model_nthu")

# --------------------------------------------------------------------------- #
# Descubrimiento de secuencias                                                 #
# --------------------------------------------------------------------------- #

# Captura: (numero, glasses|noglasses, resto)
# Nombres como: 001_glasses_0042.jpg  /  006_noglasses_00123.png
FRAME_RE = re.compile(
    r"^(?P<num>\d+)_(?P<glasses>glasses|noglasses)_",
    re.IGNORECASE,
)


def discover_sequences(videos_dir: Path) -> list[dict]:
    """
    Recorre videos_dir/drowsy y videos_dir/notdrowsy, agrupa los frames por
    (label, numero_video, glasses/noglasses) y devuelve una lista de dicts:
        {
          "label":     "drowsy" | "notdrowsy",
          "num":       "001",
          "glasses":   "glasses" | "noglasses",
          "frames":    [Path, Path, ...],   # ordenados
          "seq_id":    "drowsy/001_glasses",
        }
    """
    sequences: dict[tuple, dict] = {}

    for label_dir in ("drowsy", "notdrowsy"):
        src = videos_dir / label_dir
        if not src.exists():
            log.warning(f"Directorio no encontrado, se omite: {src}")
            continue

        for img_path in sorted(src.iterdir()):
            if img_path.suffix.lower() not in (".jpg", ".jpeg", ".png", ".bmp"):
                continue
            m = FRAME_RE.match(img_path.name)
            if not m:
                log.debug(f"  Nombre no coincide con patrón, se omite: {img_path.name}")
                continue

            num     = m.group("num")
            glasses = m.group("glasses").lower()
            key     = (label_dir, num, glasses)

            if key not in sequences:
                sequences[key] = {
                    "label":   label_dir,
                    "num":     num,
                    "glasses": glasses,
                    "frames":  [],
                    "seq_id":  f"{label_dir}/video{num}_{glasses}",
                }
            sequences[key]["frames"].append(img_path)

    result = sorted(sequences.values(), key=lambda s: (s["label"], s["num"], s["glasses"]))

    log.info(f"Secuencias descubiertas: {len(result)}")
    for s in result:
        log.info(f"  [{s['seq_id']:35s}] {len(s['frames'])} frames")

    if not result:
        raise FileNotFoundError(
            f"No se encontraron frames con patrón NNN_glasses/noglasses en {videos_dir}"
        )
    return result


# --------------------------------------------------------------------------- #
# Cámara virtual                                                               #
# --------------------------------------------------------------------------- #

def open_vcam(device: str, width: int, height: int, fps: int):
    try:
        import pyvirtualcam
    except ImportError:
        raise RuntimeError("Instalá pyvirtualcam: pip install pyvirtualcam")

    log.info(f"Abriendo cámara virtual {device} @ {width}x{height} {fps}fps")
    cam = pyvirtualcam.Camera(
        width=width, height=height, fps=fps,
        device=device,
        fmt=pyvirtualcam.PixelFormat.BGR,
    )
    log.info(f"Cámara virtual lista: {cam.device}")
    return cam


# --------------------------------------------------------------------------- #
# Test principal                                                               #
# --------------------------------------------------------------------------- #

class NTHUModelTest:

    def __init__(
        self,
        videos_dir: Path,
        virtual_device: str = "/dev/video10",
        fps: int = 25,
        frame_width: int = 320,
        frame_height: int = 240,
        frame_skip: int = 1,
        dry_run: bool = False,
    ):
        self.videos_dir    = videos_dir
        self.virtual_device = virtual_device
        self.fps           = fps
        self.frame_width   = frame_width
        self.frame_height  = frame_height
        self.frame_skip    = frame_skip
        self.dry_run       = dry_run
        self.all_results: list[dict] = []

    # ------------------------------------------------------------------ #
    # Importar detector                                                    #
    # ------------------------------------------------------------------ #

    def _load_detector(self):
        repo_root = Path(__file__).resolve().parent.parent
        if str(repo_root) not in sys.path:
            sys.path.insert(0, str(repo_root))
        log.info(f"repo_root: {repo_root}")

        from vision.mediapipe_detector import Mediapipe_Detector
        log.info("Mediapipe_Detector importado OK")
        return Mediapipe_Detector()

    # ------------------------------------------------------------------ #
    # Procesar una secuencia                                               #
    # ------------------------------------------------------------------ #

    def _process_sequence(self, seq: dict, detector, vcam) -> dict:
        seq_id   = seq["seq_id"]
        label    = seq["label"]
        num      = seq["num"]
        glasses  = seq["glasses"]
        frames   = seq["frames"]

        log.info(f"{'─'*55}")
        log.info(f"SECUENCIA  {seq_id}  ({len(frames)} frames)")
        log.info(f"{'─'*55}")

        stats = {
            "seq_id":              seq_id,
            "label":               label,
            "video_num":           num,
            "glasses":             glasses,
            "frames_total":        len(frames),
            "frames_procesados":   0,
            "frames_sin_rostro":   0,
            "yawns":               0,
            "nods":                0,
            "eyes_closed_frames":  0,
            "asleep_frames":       0,
            "phone_frames":        0,
            "detect_errors":       0,
            "fps_real":            0.0,
            "duracion_s":          0.0,
        }

        t_start = time.perf_counter()

        for i, img_path in enumerate(frames):

            # submuestreo
            if i % self.frame_skip != 0:
                continue

            frame = cv2.imread(str(img_path))
            if frame is None:
                log.warning(f"  No se pudo leer: {img_path.name}")
                stats["detect_errors"] += 1
                continue

            frame = cv2.resize(frame, (self.frame_width, self.frame_height))

            # enviar a la cámara virtual
            if vcam is not None:
                vcam.send(frame)
                vcam.sleep_until_next_frame()

            # detectar
            try:
                t0 = time.perf_counter()
                _, yawn, eyes_closed, closed_frames, nod, nod_count, mouth_open, phone = \
                    detector.detect(frame)
                detect_ms = (time.perf_counter() - t0) * 1000

                stats["frames_procesados"] += 1

                if eyes_closed:
                    stats["eyes_closed_frames"] += 1
                if closed_frames >= 45:
                    stats["asleep_frames"] += 1
                if yawn:
                    stats["yawns"] += 1
                if nod:
                    stats["nods"] += 1
                if phone:
                    stats["phone_frames"] += 1

                # log cada 100 frames
                if stats["frames_procesados"] % 100 == 0:
                    log.debug(
                        f"  [{img_path.name}] detect={detect_ms:.1f}ms | "
                        f"eyes_closed={eyes_closed} cf={closed_frames} "
                        f"yawn={yawn} nod={nod} phone={phone}"
                    )

            except Exception as exc:
                stats["detect_errors"] += 1
                log.warning(f"  detect() error en {img_path.name}: {exc}")

        elapsed = time.perf_counter() - t_start
        stats["fps_real"]    = round(stats["frames_procesados"] / elapsed, 2) if elapsed > 0 else 0
        stats["duracion_s"]  = round(elapsed, 2)

        pct_closed = (
            100 * stats["eyes_closed_frames"] / stats["frames_procesados"]
            if stats["frames_procesados"] else 0
        )

        log.info(
            f"  RESULTADO {seq_id}:\n"
            f"    frames procesados : {stats['frames_procesados']}/{stats['frames_total']}\n"
            f"    yawns             : {stats['yawns']}\n"
            f"    nods              : {stats['nods']}\n"
            f"    eyes_closed       : {stats['eyes_closed_frames']} ({pct_closed:.1f}%)\n"
            f"    asleep_frames     : {stats['asleep_frames']}\n"
            f"    phone_frames      : {stats['phone_frames']}\n"
            f"    detect_errors     : {stats['detect_errors']}\n"
            f"    fps_real          : {stats['fps_real']}\n"
            f"    duracion_s        : {stats['duracion_s']}"
        )
        return stats

    # ------------------------------------------------------------------ #
    # Run                                                                  #
    # ------------------------------------------------------------------ #

    def run(self):
        log.info("=" * 60)
        log.info("TEST MODELO NTHU — mediapipe_detector")
        log.info(f"videos_dir : {self.videos_dir}")
        log.info(f"dry_run    : {self.dry_run}")
        log.info(f"fps        : {self.fps}")
        log.info(f"frame_skip : {self.frame_skip}")
        log.info("=" * 60)

        sequences = discover_sequences(self.videos_dir)

        log.info("Cargando Mediapipe_Detector …")
        try:
            detector = self._load_detector()
        except Exception as exc:
            log.critical(f"No se pudo cargar el detector: {exc}", exc_info=True)
            sys.exit(1)

        vcam = None
        if not self.dry_run:
            try:
                vcam = open_vcam(self.virtual_device, self.frame_width, self.frame_height, self.fps)
            except RuntimeError as exc:
                log.error(f"vcam no disponible: {exc}")
                log.warning("Continuando en dry_run (sin pyvirtualcam)")

        try:
            for seq in sequences:
                result = self._process_sequence(seq, detector, vcam)
                self.all_results.append(result)
        finally:
            detector.close()
            log.info("Detector cerrado")
            if vcam is not None:
                vcam.close()
                log.info("Cámara virtual cerrada")

        self._print_summary()
        self._save_results()

    # ------------------------------------------------------------------ #
    # Resumen final                                                        #
    # ------------------------------------------------------------------ #

    def _print_summary(self):
        log.info("")
        log.info("=" * 60)
        log.info("RESUMEN POR SECUENCIA")
        log.info("=" * 60)
        log.info(
            f"  {'seq_id':35s} | {'frames':>6} | {'yawns':>5} | "
            f"{'nods':>4} | {'closed%':>7} | {'errors':>6}"
        )
        log.info("  " + "─" * 75)

        for r in self.all_results:
            pct = (
                100 * r["eyes_closed_frames"] / r["frames_procesados"]
                if r["frames_procesados"] else 0
            )
            log.info(
                f"  {r['seq_id']:35s} | {r['frames_procesados']:>6} | "
                f"{r['yawns']:>5} | {r['nods']:>4} | {pct:>6.1f}% | "
                f"{r['detect_errors']:>6}"
            )

        log.info("")
        log.info("RESUMEN POR LABEL")
        log.info("=" * 60)
        for label in ("drowsy", "notdrowsy"):
            sub = [r for r in self.all_results if r["label"] == label]
            if not sub:
                continue
            total_f  = sum(r["frames_procesados"]  for r in sub)
            total_y  = sum(r["yawns"]              for r in sub)
            total_n  = sum(r["nods"]               for r in sub)
            total_ec = sum(r["eyes_closed_frames"] for r in sub)
            pct_ec   = 100 * total_ec / total_f if total_f else 0
            log.info(
                f"  [{label:9s}]  secuencias={len(sub)}  frames={total_f}  "
                f"yawns={total_y}  nods={total_n}  eyes_closed={pct_ec:.1f}%"
            )

        log.info("")
        log.info("RESUMEN POR NUMERO DE VIDEO")
        log.info("=" * 60)
        by_num: dict[str, list] = defaultdict(list)
        for r in self.all_results:
            by_num[r["video_num"]].append(r)
        for num in sorted(by_num):
            sub = by_num[num]
            log.info(f"  Video {num}:")
            for r in sub:
                pct = (
                    100 * r["eyes_closed_frames"] / r["frames_procesados"]
                    if r["frames_procesados"] else 0
                )
                log.info(
                    f"    [{r['label']:9s} / {r['glasses']:10s}]  "
                    f"frames={r['frames_procesados']}  yawns={r['yawns']}  "
                    f"nods={r['nods']}  eyes_closed={pct:.1f}%"
                )

    def _save_results(self):
        json_file = LOG_DIR / f"test_model_nthu_{RUN_TS}_results.json"
        with open(json_file, "w", encoding="utf-8") as f:
            json.dump(self.all_results, f, indent=2, ensure_ascii=False)
        log.info(f"JSON guardado en : {json_file}")
        log.info(f"Log guardado en  : {LOG_FILE}")


# --------------------------------------------------------------------------- #
# CLI                                                                          #
# --------------------------------------------------------------------------- #

def parse_args():
    p = argparse.ArgumentParser(
        description="Test modelo NTHU: frames → pyvirtualcam → mediapipe_detector"
    )
    p.add_argument(
        "--videos_dir", type=Path,
        default=Path(__file__).parent / "videos",
        help="Directorio raíz con subcarpetas drowsy/ y notdrowsy/ (default: tests/videos)",
    )
    p.add_argument("--device",     default="/dev/video10", help="Dispositivo v4l2loopback")
    p.add_argument("--fps",        type=int, default=25,   help="FPS (default: 25)")
    p.add_argument("--width",      type=int, default=320,  help="Ancho frame (default: 320)")
    p.add_argument("--height",     type=int, default=240,  help="Alto frame (default: 240)")
    p.add_argument("--frame_skip", type=int, default=1,    help="Procesar 1 de cada N frames")
    p.add_argument("--dry_run",    action="store_true",    help="Sin pyvirtualcam")
    return p.parse_args()


if __name__ == "__main__":
    args = parse_args()

    if not args.videos_dir.exists():
        log.critical(f"videos_dir no existe: {args.videos_dir}")
        sys.exit(1)

    NTHUModelTest(
        videos_dir=args.videos_dir,
        virtual_device=args.device,
        fps=args.fps,
        frame_width=args.width,
        frame_height=args.height,
        frame_skip=args.frame_skip,
        dry_run=args.dry_run,
    ).run()