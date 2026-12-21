import argparse
import math
import sys
import time
from pathlib import Path
import cv2 as cv
from ultralytics import YOLO
from vision.model_path import latest_model_path
from control.pan_control import PanController, PanLink

ROOT = Path(__file__).resolve().parent

def balloon_offset(boxes, frame_width, frame_height):
    if boxes is None or len(boxes) == 0:
        return None
    best_index = int(boxes.conf.argmax().item())
    left, top, right, bottom = boxes.xyxy[best_index].tolist()
    x, y = (left + right) / 2, (top + bottom) / 2
    return x, y, x - frame_width / 2, y - frame_height / 2

def parse_args():
    parser = argparse.ArgumentParser(description = __doc__)
    parser.add_argument('--camera', type = int, default = 0, help = 'OpenCV camera index')
    parser.add_argument('--port', help = 'Arduino serial port, or auto. Omit for detector-only mode.')
    parser.add_argument('--no-unmirror', action = 'store_true', help = 'Keep the raw camera orientation instead of correcting its mirrored image')
    parser.add_argument('--reverse', action = 'store_true', help = 'Reverse the initial pan direction')
    parser.add_argument('--paused', action = 'store_true', help = 'Start with tracking paused')
    parser.add_argument('--min-angle', type = float, default = 45)
    parser.add_argument('--max-angle', type = float, default = 135)
    parser.add_argument('--gain', type = float, default = 35)
    parser.add_argument('--max-speed', type = float, default = 25, help = 'Maximum degrees per second')
    parser.add_argument('--dead-zone', type = float, default = 0.08)
    parser.add_argument('--confidence', type = float, default = 0.5)
    parser.add_argument('--confirm-seconds', type = float, default = 0.3, help = 'Require a stable detection before moving')
    parser.add_argument('--video', type = Path, help = 'Test detection on a recording instead of a webcam')
    parser.add_argument('--headless', action = 'store_true')
    parser.add_argument('--max-frames', type = int, default = 0, help = 'Stop after this many frames (0 = unlimited)')
    args = parser.parse_args()

    if args.video and args.port:
        parser.error('--video cannot drive the physical servo; omit --port for recorded-video tests')
    if args.headless and not args.video and args.max_frames <= 0:
        parser.error('Headless camera tests require --max-frames')
    if not 0 < args.confidence <= 1 or args.max_frames < 0 or not math.isfinite(args.confirm_seconds) or args.confirm_seconds < 0:
        parser.error('Invalid confidence or frame count')
    return args

def main():
    args = parse_args()
    unmirror = not args.video and not args.no_unmirror
    direction = 1 if unmirror else -1

    if args.reverse:
        direction *= -1
    controller = PanController(minimum=args.min_angle, maximum=args.max_angle,
                               direction=direction, gain=args.gain,
                               max_speed=args.max_speed, dead_zone=args.dead_zone)
    model = YOLO(latest_model_path())
    link = None
    cap = None
    enabled = not args.paused
    acquisition_start = None
    acquisition_hits = 0
    frames = detections = 0
    try:
        cap = cv.VideoCapture(str(args.video)) if args.video else cv.VideoCapture(args.camera, cv.CAP_AVFOUNDATION)
        
        if not cap.isOpened():
            raise RuntimeError('Cannot open camera/video. Close QuickTime and check camera access.')
        if not args.video:
            cap.set(cv.CAP_PROP_FRAME_WIDTH, 640)
            cap.set(cv.CAP_PROP_FRAME_HEIGHT, 480)
            cap.set(cv.CAP_PROP_FPS, 30)
        ret, frame = cap.read()
        if not ret:
            raise RuntimeError('Camera/video opened but did not deliver a frame')
        if args.port:
            link = PanLink(args.port)
            controller.minimum = max(controller.minimum, link.minimum)
            controller.maximum = min(controller.maximum, link.maximum)
            if controller.minimum >= controller.maximum:
                raise ValueError('Requested limits do not overlap the firmware limits')
            controller.angle = min(controller.maximum, max(controller.minimum, float(link.angle)))
            print(f'Arduino ready on {link.port}; pan limits {controller.minimum:g}–{controller.maximum:g} degrees', flush=True)
        print('Q quit | Space pause/resume | R reverse pan direction. No balloon = hold position.', flush=True)
        if link is None:
            print('Detector-only mode (no servo commands). Add --port auto for tracking.', flush=True)
        
        while ret:
            if unmirror:
                frame = cv.flip(frame, 1)
            results = model.predict(source = frame, conf = args.confidence, verbose = False)
            now = time.monotonic()
            height, width = frame.shape[:2]
            offset = balloon_offset(results[0].boxes, width, height)

            if offset is not None:
                if acquisition_start is None:
                    acquisition_start = now
                acquisition_hits += 1
                detections += 1
            else:
                acquisition_start = None
                acquisition_hits = 0

            confirmed = offset is not None and acquisition_hits >= 3 and now - acquisition_start >= args.confirm_seconds
            angle = controller.update(offset[2] if confirmed else None, width, now, enabled)
            if link:
                link.send(angle, now)
            frames += 1

            if not args.headless:
                annotated = results[0].plot()
                center = (round(width / 2), round(height / 2))
                cv.drawMarker(annotated, center, (255, 255, 255), cv.MARKER_CROSS, 24, 2)

                half_zone = round(width / 2 * args.dead_zone)
                for x in (center[0] - half_zone, center[0] + half_zone):
                    cv.line(annotated, (x, 0), (x, height), (120, 120, 120), 1)

                mode = ('TRACKING' if enabled else 'PAUSED') if link else 'DETECTOR ONLY'

                if link and enabled and offset is not None and not confirmed:
                    mode = 'ACQUIRING'
                if offset is None:
                    message = f'{mode} | No balloon: hold'
                else:
                    x, y, error_x, error_y = offset
                    target = (round(x), round(y))
                    cv.circle(annotated, target, 6, (0, 255, 255), -1)
                    cv.line(annotated, center, target, (0, 255, 255), 2)
                    message = f'{mode} | x={error_x:+.0f}px | pan={angle:.1f}deg'

                cv.putText(annotated, message, (12, 27), cv.FONT_HERSHEY_SIMPLEX, .55, (0, 0, 0), 4, cv.LINE_AA)
                cv.putText(annotated, message, (12, 27), cv.FONT_HERSHEY_SIMPLEX, .55, (255, 255, 255), 1, cv.LINE_AA)
                cv.putText(annotated, f'Q quit  SPACE pause  R reverse | direction {controller.direction:+d}', (12, height - 12),
                           cv.FONT_HERSHEY_SIMPLEX, .48, (255, 255, 255), 1, cv.LINE_AA)
                cv.imshow('Balloon pan tracker', annotated)

                key = cv.waitKey(1) & 0xFF
                if key == ord('q'):
                    break
                if key == ord(' '):
                    enabled = not enabled
                    controller.filtered_error = None
                    print('Tracking resumed' if enabled else 'Tracking paused', flush=True)
                if key == ord('r'):
                    controller.reverse()
                    print(f'Pan direction reversed to {controller.direction:+d}', flush=True)

            if args.max_frames and frames >= args.max_frames:
                break
            ret, frame = cap.read()
        print(f'Processed {frames} frames; balloon detected in {detections}.', flush=True)
        if not args.video and not ret:
            raise RuntimeError('Camera stopped delivering frames')
        
    finally:
        if link:
            link.close()
        if cap:
            cap.release()
        cv.destroyAllWindows()


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        pass
    except Exception as exc:
        print(f'Error: {exc}', file = sys.stderr)
        sys.exit(1)
