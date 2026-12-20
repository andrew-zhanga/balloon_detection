# Pan-only balloon tracker hardware

Revision: **2026-12-20**. This documents the prototype's wiring and materials. The webcam supplies images to a Mac running a fine-tuned YOLO11n balloon detector; Python sends pan-angle commands over USB to an Arduino UNO R4 Minima. One servo rotates the camera horizontally. Tilt is not connected.

![Pan-only balloon tracker wiring](wiring.svg)

## Connections

Disconnect USB and the external supply before changing wiring.

| From | To | Purpose |
| --- | --- | --- |
| Webcam USB | Mac USB port / adapter | Camera video and power |
| Mac USB | UNO R4 Minima USB-C | Arduino power, sketch upload, serial commands |
| Arduino D9 | Servo signal lead (orange on the referenced SG92R) | Servo control pulses |
| External supply +5V, through jack center contact | Breadboard positive rail | Servo power |
| Breadboard positive rail | Servo red lead | +5V |
| Jack sleeve / supply negative | Breadboard ground rail | Power return |
| Servo brown lead | Same ground rail | Servo ground |
| Arduino GND | Same ground rail | Shared signal reference |
| Jack switched contact | Unconnected | Not used |

The Arduino is USB-powered; external +5V supplies the servo only. External +5V is not connected to Arduino 5V, VIN, or its onboard barrel input. The servo power jack here is a separate breadboard component.

The diagram labels jack contacts by **electrical function**. Determine the physical terminal layout from the actual jack's datasheet and verify polarity with a multimeter. The [Adafruit #373 jack documentation](https://www.adafruit.com/product/373) describes its terminal arrangement; other jacks may differ. The jack is a connector, not a voltage regulator. Breadboard rails can have breaks: supply negative, servo ground, and Arduino GND must have electrical continuity. Jumper colors in a build can differ; the table describes the servo's own leads.

## Materials / bill of materials

Quantities describe one active pan axis. Product pages are references for the components discussed during the build, not proof of an exact purchased SKU. See [bom.csv](bom.csv) for a spreadsheet-friendly copy.

| Qty | Item | Specification / role | Identification |
| --- | --- | --- | --- |
| 1 | Arduino UNO R4 Minima | USB-connected servo controller; signal on D9 | Board identified during upload |
| 1 | USB webcam | Detected as “USB 2.0 PC Cam”; video to Mac | Brand / exact model unrecorded |
| 1 | Micro servo | Pan axis; signal, +5V, ground | TowerPro SG92R referenced in build; replacement model awaiting confirmation ([reference](https://www.adafruit.com/product/169)) |
| 1 | Regulated DC supply | 5V DC, 2A, center-positive 2.1 mm plug | Voltage / polarity previously checked during setup; [reference](https://www.adafruit.com/product/276) |
| 1 | Breadboard-compatible DC jack | 2.1 mm; connects external supply to rails | [Adafruit #373 reference](https://www.adafruit.com/product/373); exact installed SKU unrecorded |
| 1 | Solderless breadboard | Servo power distribution and shared ground | Size / model unrecorded |
| As needed | Jumper wires | Jack-to-rails, servo power / ground, D9 signal, Arduino ground | Connector types depend on servo header and board |
| 1 set | Pan base / camera mounting hardware | Servo horn, screws, base, camera attachment | [Mini Pan-Tilt Kit assembly reference](https://learn.adafruit.com/mini-pan-tilt-kit-assembly); exact mount and camera fastener unrecorded |
| 1 | USB data cable for Arduino | USB-C at UNO R4 Minima; host connector as needed | Must support data |
| As needed | USB adapter / hub | Connect webcam and Arduino to laptop | Only if required by host ports |
| 1 | Mac laptop | Camera capture, model inference, serial control | Existing host; not a dedicated embedded computer |
| 1+ | Balloon | Tracking target | Test material |

Tools used during setup: multimeter for supply voltage / polarity checks; small screwdriver for servo / mount hardware. Tools are separate from the installed circuit. The second servo normally associated with a full pan-tilt kit is not part of this active circuit.

## Mounting and control settings

- Attach the webcam to the rotating part of the pan mount; secure the stationary base.
- Leave slack in the webcam cable throughout the pan range so it does not pull the mount.
- The current local firmware uses D9, a 90° starting command, a 45°–135° software range, and 115200-baud USB serial.
- Travel limits are software settings for this prototype, not guaranteed mechanical clearance for every mount. Verify clearance on the actual assembly.
- The displayed pan angle is the requested angle. There is no independent position sensor confirming the physical angle.

## Build status

Documentation added on 2026-12-20 for the December 19–20 integration work. Firmware compilation, upload, and USB handshake were checked locally. Physical following still needs verification: changing displayed angles alone does not demonstrate servo movement. The detector can mistake a person's head for a balloon.

This documentation commit describes the hardware; it does not synchronize the latest local Python tracker or Arduino sketch into the repository. Those files can be versioned in a separate code update once reviewed against the working local copy.

Useful next additions are a photo of the assembled mount, a short tracking demo, and exact replacement-servo / webcam / mount part numbers. No build photos or performance claims are included here without verification.
