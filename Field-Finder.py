import tkinter as tk
from tkinter import filedialog, messagebox
import fitz  # PyMuPDF
from PIL import Image, ImageTk
from extract import extract_text # extract.py is for pulling text from a selection of a PDF
import json

# The main application class, it's responsible for creating the main window and
# orchestrating the major UI components. It inherits from tk.tk
class App(tk.Tk):

    def __init__(self):

        super().__init__() # Initializing parent class
        
        # --- Window Configuration ---

        self.title("Modular GUI Application") # Window title
        self.geometry("1000x700") # Set a default window size

        # --- Layout Creation ---

        # The main window is split into two main frames: a sidebar and a content area.
        # self.pdf_frame needs access to sidebar functions but it has not been created
        # at this point, we will save to self.pdf_frame.sidebar later.
        self.pdf_frame = pdfFrame(self)
        self.pdf_frame.pack(side="left", fill="both", expand=True, padx=10, pady=10)

        # Here we are passing the refrence to the Pdf viewing window (self.pdf_frame), this
        # allows for buttons in sidebar() to access functions in pdfFrame().
        self.sidebar = Sidebar(self, self.pdf_frame)
        self.sidebar.pack(side="right", fill="y", padx=(0, 10), pady=10)

        # Now that sidebar class has been loaded we can save a refence to it for the pdf_frame class to use.
        self.pdf_frame.sidebar = self.sidebar

    def resize_window(self, width, height):

        # First ensure the layout is ready, then update window size.
        self.update_idletasks()
        self.geometry(f"{width}x{height}")

    
# ------ Sidebar Section ------

# Manages the sidebar frame on the right.
# It contains all the controls, buttons, and lists.
class Sidebar(tk.Frame):

    def __init__(self, parent, pdf_frame):

        # Initialize the parent class (tk.Frame) while
        # also setting a background color and width of the frame.
        super().__init__(parent, bg="#f0f0f0", width=400)

        # saving reference to pdfFrame() methods
        self.pdf_frame = pdf_frame

        # This prevents the frame from shrinking to fit its contents.
        self.pack_propagate(False) 

        # --- Add Widgets to the Sidebar ---
        self.add_section_title("Controls")
        self.add_button("Load PDF", self.pdf_frame.open_pdf)
        self.add_separator()
        self.add_section_title("Fields")
        self.fieldsList = self.create_list_box() # refrence to fields Listbox

    # A helper method to easily add styled titles/labels
    def add_section_title(self, text):
    
        label = tk.Label(self, text=text, font=("Helvetica", 12, "bold"), bg=self["bg"]) # Instantiating a new label obj
        label.pack(pady=(10, 5), padx=10, anchor="w") 
        return label
    
    # A helper method to add a button. The command can be assigned later.
    def add_button(self, text, command):

        button = tk.Button(self, text=text, command=command)
        button.pack(pady=5, padx=10, fill="x")
        
        return button
    
    # Adds a visual separator line.
    def add_separator(self):

        separator = tk.Frame(self, height=2, bg="#cccccc")
        separator.pack(fill="x", padx=10, pady=10)
        return separator
    
    def create_list_box(self):

        listbox = tk.Listbox(self, width=0)
        listbox.pack()
        return listbox



class pdfFrame(tk.Frame):

    def __init__(self, parent):
       
        # Initialize the parent class (tk.Frame) while also 
        # setting a background color and width of the frame.
        super().__init__(parent, bg="#ffffff")
        
        # save refrence to parent class App().
        self.app = parent

        # Create var for sidebar class reference to be saved after its created in App() class
        self.sidebar = None

        # Set other class vars:
        self.canvas = None
        self.image_tk = None
        self.rect_start_x = None
        self.rect_start_y = None
        self.current_rect_id = None
        self.pdf_path = None
        self.doc = None
        self.scale_factor = 1.0

        # Tracking select steps vars
        self.selection_step = 1
        self.field_and_value_text = ""

    # ------ Selecting and displaying the PDF ------

    # Opens a file dialog to select a PDF and displays the first page.
    def open_pdf(self):
        
        # This section will open the windows file explorer, filtering for only PDFs and will
        # save the selection to self.pdf_path
        self.pdf_path = filedialog.askopenfilename(
            title="Select a PDF file",
            filetypes=[("PDF files", "*.pdf")]
        )

        # If no filepath is given the function will exit
        if not self.pdf_path:
            return

        # Attempt to open the selected PDF
        try:
            self.doc = fitz.open(self.pdf_path) # self.doc is set to the open instance of selected PDF
            self.currentPageNum = 0
            self.display_page(self.currentPageNum) # Display the first page
        except Exception as errMsg:
            print(f"Error opening or processing PDF: {errMsg}")
            #self.label.config(text=f"Error: {errMsg}") # FOR STATUS FIELD

    # Renders and displays a specified page of the PDF on the canvas.
    def display_page(self, page_num):
        
        # Clear previous canvas if any
        if self.canvas:
            self.canvas.destroy()

        page = self.doc.load_page(page_num) # loading page of PDF and saving to var

        # --- Calculate scale factor to fit PDF on the screen ---

        # Getting user screen size
        screen_w = self.app.winfo_screenwidth() * 0.8
        screen_h = self.app.winfo_screenheight() * 0.7
        
        # Checking if PDF is bigger than current user screen:
        # If so, we will scale it down with logic below.
        # If not, PDF size will be the same.
        if page.rect.width > screen_w or page.rect.height > screen_h:
            scale_w = screen_w / page.rect.width
            scale_h = screen_h / page.rect.height
            self.scale_factor = min(scale_w, scale_h)
        else:
            self.scale_factor = 1.0

        mat = fitz.Matrix(self.scale_factor, self.scale_factor) # Setting the scale of W and H to our calculated scale.
        pix = page.get_pixmap(matrix=mat) # Converting PDF page to pixel image for viewing with scaling settings (mat)
        
        # --- Convert to a Tkinter-compatible image ---

        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        self.image_tk = ImageTk.PhotoImage(image=img)

        # --- Create Canvas and display PDF image ---

        self.canvas = tk.Canvas(self, width=pix.width, height=pix.height, cursor="cross")
        self.canvas.create_image(0, 0, anchor=tk.NW, image=self.image_tk)
        self.canvas.pack(fill=tk.BOTH, expand=True)

        # Store bounds of PDF in canvas coordinates
        self.pdf_bounds = (0, 0, pix.width, pix.height)

        # --- Bind mouse events ---

        self.canvas.bind("<ButtonPress-1>", self.on_mouse_press)
        self.canvas.bind("<B1-Motion>", self.on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_mouse_release)

        # Lastly update the window size to fit the PDF.
        self.app.resize_window(pix.width+300, pix.height+80) # Adjust size window is made when PDF is loaded.

        #self.label.config(text=f"Opened: {self.pdf_path.split('/')[-1]}\nClick and drag to select fields.") # FOR STATUS FIELD

    # ------ Mouse Actions ------

    # Records the starting position of the rectangle.
    def on_mouse_press(self, event):
        
        # Checking if "self" obj has a value for pdf_bounds attribute.
        if not hasattr(self, 'pdf_bounds'):
            return
        
        # defining the cords of the PDF bounds
        x1, y1, x2, y2 = self.pdf_bounds

        # capturing where user is clicking
        click_x = self.canvas.canvasx(event.x)
        click_y = self.canvas.canvasy(event.y)

        # Checking if where user clicked is within PDF bounds, if not we ignore the click.
        if not (x1 <= click_x <= x2 and y1 <= click_y <= y2):
            return  # Ignore clicks outside PDF


        self.rect_start_x = self.canvas.canvasx(event.x)
        self.rect_start_y = self.canvas.canvasy(event.y)
        
        # Create a new rectangle
        self.current_rect_id = self.canvas.create_rectangle(
            self.rect_start_x, self.rect_start_y,
            self.rect_start_x, self.rect_start_y,
            outline='red', width=2
        )

    # Updates the rectangles dimensions as the mouse is dragged.
    def on_mouse_drag(self, event):
        
        if self.current_rect_id:
            cur_x = self.canvas.canvasx(event.x)
            cur_y = self.canvas.canvasy(event.y)
            self.canvas.coords(self.current_rect_id, self.rect_start_x, self.rect_start_y, cur_x, cur_y)

    # Finalizes the rectangle and prints its coordinates.
    def on_mouse_release(self, event):

        if self.current_rect_id:
            end_x = self.canvas.canvasx(event.x)
            end_y = self.canvas.canvasy(event.y)
            
            # Ensures start coordinates are top-left and end coordinates are bottom-right
            x0 = min(self.rect_start_x, end_x)
            y0 = min(self.rect_start_y, end_y)
            x1 = max(self.rect_start_x, end_x)
            y1 = max(self.rect_start_y, end_y)

            # --- Un-scale coordinates back to original PDF dimensions ---
            original_x0 = x0 / self.scale_factor
            original_y0 = y0 / self.scale_factor
            original_x1 = x1 / self.scale_factor
            original_y1 = y1 / self.scale_factor

            print("--- New Bounding Box ---")
            print(f"Canvas Coords (scaled): (x0={x0:.2f}, y0={y0:.2f}), (x1={x1:.2f}, y1={y1:.2f})")
            print(f"Original PDF Coords:  (x0={original_x0:.2f}, y0={original_y0:.2f}), (x1={original_x1:.2f}, y1={original_y1:.2f})")
            print(f"Ready to use with PyMuPDF: fitz.Rect({original_x0:.2f}, {original_y0:.2f}, {original_x1:.2f}, {original_y1:.2f})\n")

            currentRect = (original_x0, original_y0, original_x1, original_y1)

            foundText = extract_text(self.pdf_path, self.currentPageNum, self.scale_factor, currentRect)
            
            print("EXTRACTED TEXT: ", foundText)

            self.list_field_or_value(foundText)

            # Reset for next rectangle
            self.current_rect_id = None
            self.rect_start_x = None
            self.rect_start_y = None

    # ------ Adding field info to sidebar ------

    # When the user first selects an item we will assume it is the field label, we will only
    # save the text of the field label when making the first selection. Once we have detected
    # that the user is making their second selection we will assume it is the value, then
    # proceed to pair the value text with the label text. With this pair we will then call a
    # function to add it to the fields list on the sidebar.
    def list_field_or_value(self, currSelectionText):

        if self.selection_step == 1:

            # saving found text from 1st selection (field) to str to have 2nd
            # selection (value) concatenated in next selection
            self.field_and_value_text = "FIELD: " + currSelectionText
            self.selection_step = 2

        elif self.selection_step == 2:

            self.field_and_value_text += " VALUE: " + currSelectionText

            # call function to add field_and_value_text to sidebar
            self.sidebar.fieldsList.insert(tk.END, self.field_and_value_text)

            # resetting text and select step for next field/value pair selection
            self.field_and_value_text = "" 
            self.selection_step = 1

# ------ Starting App ------

if __name__ == "__main__":
    # Create the application instance and run the main loop.
    app = App()
    app.mainloop()
