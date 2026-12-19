import cv2 as cv
import numpy as np
import sys
from pathlib import Path

def convert_annotation(line):
    numbers = line.split()

    if not numbers:
        return None

    identification = int(numbers[0])

    if identification not in (0, 1, 2, 3):
        raise ValueError(f"Unknown class ID: {identification}")

    coordinates = list(map(float, numbers[1:]))

    if len(numbers) == 5:
        boxX, boxY, box_width, box_height = coordinates

    elif len(numbers) >= 7 and (len(numbers) - 1) % 2 == 0:
        xs = coordinates[0::2]
        ys = coordinates[1::2]

        left = min(xs)
        right = max(xs)
        top = min(ys)
        bottom = max(ys)

        boxX = (left + right) / 2
        boxY = (top + bottom) / 2
        box_width = right - left
        box_height = bottom - top

    else:
        raise ValueError("Unexpected annotation format")

    if not all(np.isfinite(coordinates)):
        raise ValueError("Coordinates contain Na or infinity")

    if identification == 2:
        return None

    return [0, boxX, boxY, box_width, box_height]

def convert_label_file(source, destination):
    with open(source, "r") as source:
        with open(destination, "w") as destination:
            for line in source:
                annotation = convert_annotation(line)
                
                if(annotation == None):
                    continue
                
                if annotation[0] != 0:
                    raise ValueError("Convereted annotation must have ID = 0")
   
                row = " ".join(map(str, annotation))
                destination.write(row + "\n")

def convert_dataset(input_dir, output_dir):
    source = Path(input_dir)
    destination = Path(output_dir)

    if not source.is_dir():
        raise FileNotFoundError(f"Input folder does not exist: {source}")

    if source.resolve() == destination.resolve():
        raise ValueError("Input and output folders must be different")

    destination.mkdir(parents=True, exist_ok=True)

    for file in source.glob("*.txt"):
        new_path = destination / file.name
        convert_label_file(file, new_path)
    
    input_files = list(source.glob("*.txt"))
    output_files = list(destination.glob("*.txt"))

    print("Input files:", len(input_files))
    print("Output files:", len(output_files))