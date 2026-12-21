#include <Servo.h>
#include <stdlib.h>
#include <string.h>

const int SERVO_PIN = 9;
const int MIN_ANGLE = 45;
const int MAX_ANGLE = 135;
const unsigned long STEP_MS = 30;
const unsigned long WATCHDOG_MS = 750;

Servo motor;
int angle = 90;
int target = 90;
unsigned long lastStep = 0;
unsigned long lastCommand = 0;

char input[32];
size_t inputLength = 0;
bool overflow = false;

void ready() {
  Serial.print("PAN_READY angle="); Serial.print(angle);
  Serial.print(" min="); Serial.print(MIN_ANGLE);
  Serial.print(" max="); Serial.println(MAX_ANGLE);
}

void command() {
  input[inputLength] = '\0';

  if (strcmp(input, "HELLO") == 0) {
    ready();
  } else if (strcmp(input, "STOP") == 0) {
    target = angle;
    lastCommand = millis();
  } else if (strncmp(input, "PAN ", 4) == 0) {
    char *end;
    long value = strtol(input + 4, &end, 10);
    if (end != input + 4 && 
      *end == '\0' && 
      value >= MIN_ANGLE && 
      value <= MAX_ANGLE) {
      target = (int)value;
      lastCommand = millis();
    }
  }
}

void setup() {
  Serial.begin(115200);
  motor.write(angle);
  motor.attach(SERVO_PIN);
  lastCommand = millis();
}

void loop() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n') {
      if (!overflow) command();
      inputLength = 0;
      overflow = false;
    } else if (c != '\r') {
      if (inputLength < sizeof(input) - 1 && !overflow) input[inputLength++] = c;
      else overflow = true;
    }
  }
  
  unsigned long now = millis();
  if (now - lastCommand > WATCHDOG_MS) target = angle;
  if (now - lastStep >= STEP_MS) {
    lastStep = now;
    if (angle < target) ++angle;
    else if (angle > target) --angle;
    motor.write(angle);
  }
}
