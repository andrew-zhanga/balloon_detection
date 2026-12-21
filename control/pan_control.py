import math
import time
from dataclasses import dataclass

@dataclass
class PanController:
    angle: float = 90.0
    minimum: float = 45.0
    maximum: float = 135.0
    direction: int = -1
    gain: float = 35.0 
    max_speed: float = 25.0
    dead_zone: float = 0.08
    smoothing_seconds: float = 0.15
    last_time: float = None
    filtered_error: float = None

    def __post_init__(self):
        if not (0 <= self.minimum < self.maximum <= 180):
            raise ValueError('Servo limits must satisfy 0 <= min < max <= 180')
        
        if self.direction not in (-1, 1):
            raise ValueError('Direction must be -1 or 1')
        
        if not all(math.isfinite(v) for v in (self.angle, self.gain, self.max_speed, self.dead_zone, self.smoothing_seconds)):
            raise ValueError('Controller settings must be finite')
        
        if self.gain <= 0 or self.max_speed <= 0 or not 0 <= self.dead_zone < 1 or self.smoothing_seconds < 0:
            raise ValueError('Invalid controller gain, speed, dead zone or smoothing')
        
        self.angle = min(self.maximum, max(self.minimum, self.angle))

    def update(self, error_x, frame_width, now = None, enabled = True):
        if now is None:
            now = time.monotonic()

        if self.last_time is None:
            dt = 0.0
        else:
            dt = now - self.last_time
            if dt < 0.0:
                dt = 0.0
            elif dt > 0.1:
                dt = 0.1
        self.last_time = now

        if not enabled or error_x is None:
            self.filtered_error = None
            return self.angle
        
        if frame_width <= 0 or not math.isfinite(error_x):
            raise ValueError('Expected finite horizontal error and positive frame width')
        
        #normalize error
        error = min(1.0, max(-1.0, error_x / (frame_width / 2.0)))
        
        if abs(error) <= self.dead_zone:
            self.filtered_error = None
            return self.angle
        
        if self.smoothing_seconds == 0:
            alpha = 1.0
        else:
            alpha = 1.0 - math.exp(-dt / self.smoothing_seconds)

        if self.filtered_error is None:
            self.filtered_error = error
        else:
            self.filtered_error += alpha * (error - self.filtered_error)

        speed = self.direction * self.gain * self.filtered_error

        if speed > self.max_speed:
            speed = self.max_speed
        elif speed < -self.max_speed:
            speed = -self.max_speed

        self.angle += speed * dt

        if self.angle > self.maximum:
            self.angle = self.maximum
        elif self.angle < self.minimum:
            self.angle = self.minimum

        return self.angle

    def reverse(self):
        self.direction *= -1
        self.filtered_error = None


class PanLink:
    def __init__(self, port):
        import serial
        from serial.tools import list_ports

        if port == 'auto':
            ports = [p.device for p in list_ports.comports()
                     if p.vid in (0x2341, 0x2A03) and ('R4' in (p.product or '') or p.pid == 0x0069)]
            if len(ports) != 1:
                raise RuntimeError('Expected one UNO R4. Specify --port /dev/cu.usbmodem… explicitly.')
            port = ports[0]

        self.port = port
        self.serial = serial.Serial(port, 115200, timeout = 0.1, write_timeout = 0.3)
        self.last_send = -float('inf')
        self.angle = None

        try:
            deadline = time.monotonic() + 5.0
            while time.monotonic() < deadline:
                self.serial.write(b'HELLO\n')
                reply = self.serial.readline().decode('ascii', errors='replace').strip()

                if reply.startswith('PAN_READY '):
                    values = dict(p.split('=', 1) for p in reply.split()[1:])
                    self.angle = int(values['angle'])
                    self.minimum, self.maximum = int(values['min']), int(values['max'])
                    return
                
            raise RuntimeError('No PAN_READY response. Upload arduino/balloon_pan/balloon_pan.ino first; close Serial Monitor.')
        
        except BaseException:
            self.serial.close()
            raise

    def send(self, angle, now = None):
        if now is None:
            now = time.monotonic()

        if now - self.last_send < 0.1:
            return
        
        if not math.isfinite(angle):
            raise ValueError('Nonfinite servo angle')
        
        angle = round(min(self.maximum, max(self.minimum, angle)))
        self.serial.write(f'PAN {angle}\n'.encode('ascii'))
        self.last_send = now

    def stop(self):
        self.serial.write(b'STOP\n')

    def close(self):
        try:
            self.stop()
        finally:
            self.serial.close()
