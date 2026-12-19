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

### ### ### test examples w/ this code ### ### ###

def main():
    convert_label_file("data/balloons/train/labels/_Inflated-Balloon-With-A-Pin-Inside-It_-by-Stocksy-Contributor-_Laura-Stolfi__jpeg.rf.0bc41380a9a050fd7a86aec8ec19b466.txt", "result.txt")

    for split in ("train", "valid", "test"):
        convert_dataset(
            f"data/balloons/{split}/labels",
            f"data/staging/{split}/labels"
        )

    img = cv.imread("data/balloons/train/images/_Inflated-Balloon-With-A-Pin-Inside-It_-by-Stocksy-Contributor-_Laura-Stolfi__jpeg.rf.0bc41380a9a050fd7a86aec8ec19b466.jpg")

    if img is None:
        sys.exit("Could not read the image")

    image_height, image_width = img.shape[:2]

    with open("result.txt", "r") as file:
        for line in file:
            numbers = line.split()

            if not numbers:
                continue

            if len(numbers) != 5:
                raise ValueError("Unexpected annotation format")

            boxX = float(numbers[1]) * image_width
            boxY = float(numbers[2]) * image_height
            box_width = float(numbers[3]) * image_width
            box_height = float(numbers[4]) * image_height

            left = round(boxX - box_width / 2)
            top = round(boxY - box_height / 2)
            right = round(boxX + box_width / 2)
            bottom = round(boxY + box_height / 2)

            cv.rectangle(img, (left, top), (right, bottom),
                         (255, 0, 0), 5)

            cv.putText(img, "Balloon",
                       (left, max(20, top - 10)),
                       cv.FONT_HERSHEY_SIMPLEX,
                       0.5, (0, 0, 0), 1, cv.LINE_AA)

    cv.imshow("Rectangle Image", img)
    cv.waitKey(0)
    cv.destroyAllWindows()

    ### ### ### ### ### ### ### ### ### ### ### ### ### ### ### ###

    #Capture frame video

    # cap = cv.VideoCapture(0) #0 is the # of camera ig
    # if not cap.isOpened():
    #     print("cannot open cam")
    #     exit()
    # while True:
    #     ret, frame = cap.read()
    #     if not ret:
    #         print("Can't recieve frame")
    #         break
    #     #operations on the frame
    #         #probably like send to model and like draw a rectangle around detected balloons


if __name__ == "__main__":
    main()
