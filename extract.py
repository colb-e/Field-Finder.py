import fitz
import cv2
import numpy as np
import easyocr

# pdf_path: path to PDF file
# page_num: int, 0-based index of page
# scale: float, same scale used when rendering PDF
# rect_pixels: (x0, y0, x1, y1) cord of selected field/value

def extract_text(pdf_path, page_num, scale, rect_pixels):

    doc = fitz.open(pdf_path)
    page = doc[page_num]


    # Convert pixel cords to actual PDF cords:
    selectedAreaCords = fitz.Rect(rect_pixels)

    #selectedAreaCords = fitz.Rect(
    #    rect_pixels[0] / scale,
    #    rect_pixels[1] / scale,
    #    rect_pixels[2] / scale,
    #    rect_pixels[3] / scale
    #)


    # --- Image pre-processing ---

    # zoom is currently set to 4.167 to render at about 300 dpi 
    zoom = 4.167
    
    # Only render the selcted area:
    mat = fitz.Matrix(zoom, zoom) # mat = fitz.Matrix(scale, scale)

    pix = page.get_pixmap(matrix=mat, clip=selectedAreaCords, alpha=False)

    # Convert from pixmap to NumPy array for openCV processing
    imgData = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)

    # Convert image to BGR for openCV processing
    if pix.n == 3: # 4
        imgData = cv2.cvtColor(imgData, cv2.COLOR_RGBA2BGR)

    # Grayscale and binarize the image for improved clarity of text for extraction.
    grayImg = cv2.cvtColor(imgData, cv2.COLOR_BGR2GRAY)
    binaryImg = cv2.threshold(grayImg, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]

    # Grab text from the selected area using OCR:
    reader = easyocr.Reader(['en'])
    extractedText = reader.readtext(binaryImg, detail=0)

    #textOutput = " ".join([res[1] for res in extractedText])
    textOutput = " ".join(extractedText)

    return textOutput