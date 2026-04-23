from PIL import Image, ImageDraw

# folder untuk menyimpan pattern
import os
os.makedirs("patterns", exist_ok=True)

patterns = {
    "SAND": "dots",
    "LIME": "diagonal_lines",
    "SHALE": "horizontal_lines",
    "COAL": "solid_black",
    "DOLO": "grid",
    "SILT": "small_dots",
    "CLAY": "dots_lines",
    "GRAV": "circles",
    "MUD": "horizontal_dashes",
    "BAS": "vertical_lines",
    "CHERT": "crosshatch",
    "SANDYSH": "dots_diagonal",
    "LIMYSH": "diagonal_cross",
    "MARL": "dots_grid",
    "FOSSIL": "fossil_pattern",
    "TILL": "mixed_circles",
    "GYP": "diamond_grid",
    "ANHY": "squares",
    "SILTCLAY": "dots_small",
    "SANDLIME": "dots_vertical"
}

size = 150  # size pattern

def create_pattern(name, style):
    img = Image.new("RGBA", (size, size), (255,255,255,0))
    draw = ImageDraw.Draw(img)
    
    if style == "dots":
        for x in range(0, size, 8):
            for y in range(0, size, 8):
                draw.ellipse((x,y,x+3,y+3), fill="orange")
    elif style == "small_dots":
        for x in range(0, size, 4):
            for y in range(0, size, 4):
                draw.ellipse((x,y,x+2,y+2), fill="orange")
    elif style == "horizontal_lines":
        for y in range(0, size, 4):
            draw.line((0,y,size,y), fill="gray", width=1)
    elif style == "vertical_lines":
        for x in range(0, size, 4):
            draw.line((x,0,x,size), fill="gray", width=1)
    elif style == "diagonal_lines":
        for x in range(-size, size, 8):
            draw.line((x,0,x+size,size), fill="green", width=1)
    elif style == "grid":
        for x in range(0,size,8):
            draw.line((x,0,x,size), fill="blue", width=1)
        for y in range(0,size,8):
            draw.line((0,y,size,y), fill="blue", width=1)
    elif style == "crosshatch":
        for x in range(-size, size, 8):
            draw.line((x,0,x+size,size), fill="purple", width=1)
            draw.line((x,size,x+size,0), fill="purple", width=1)
    elif style == "solid_black":
        draw.rectangle((0,0,size,size), fill="black")
    elif style == "dots_lines":
        for y in range(0, size, 8):
            draw.line((0,y,size,y), fill="brown", width=1)
        for x in range(0, size, 8):
            draw.ellipse((x,0,x+3,3), fill="brown")
    elif style == "horizontal_dashes":
        for y in range(0, size, 6):
            draw.line((0,y, size/2,y), fill="gray", width=2)
    elif style == "dots_diagonal":
        for x in range(-size, size, 8):
            draw.ellipse((x,x,x+3,x+3), fill="orange")
    elif style == "diagonal_cross":
        for x in range(-size, size, 8):
            draw.line((x,0,x+size,size), fill="blue", width=1)
            draw.line((x,size,x+size,0), fill="blue", width=1)
    elif style == "dots_grid":
        for x in range(0, size, 8):
            for y in range(0, size, 8):
                draw.ellipse((x,y,x+2,y+2), fill="green")
    elif style == "fossil_pattern":
        for x in range(0, size, 12):
            for y in range(0, size, 12):
                draw.ellipse((x,y,x+6,y+6), outline="brown", width=1)
    elif style == "mixed_circles":
        for x in range(0, size, 8):
            for y in range(0, size, 8):
                draw.ellipse((x,y,x+4,y+4), fill="gray")
                draw.ellipse((x+2,y+2,x+6,y+6), fill="black")
    elif style == "diamond_grid":
        for x in range(0, size, 8):
            for y in range(0, size, 8):
                draw.polygon([(x+4,y),(x+8,y+4),(x+4,y+8),(x,y+4)], outline="blue", fill=None)
    elif style == "squares":
        for x in range(0, size, 8):
            for y in range(0, size, 8):
                draw.rectangle((x,y,x+4,y+4), fill="gray")
    elif style == "dots_small":
        for x in range(0, size, 4):
            for y in range(0, size, 4):
                draw.ellipse((x,y,x+1,y+1), fill="brown")
    elif style == "dots_vertical":
        for x in range(0, size, 8):
            for y in range(0, size, 4):
                draw.ellipse((x,y,x+2,y+2), fill="orange")
    else:
        draw.rectangle((0,0,size,size), fill="lightgray")
    
    img.save(f"patterns/{name.lower()}.png")

# generate semua pattern
for code, style in patterns.items():
    create_pattern(code, style)

print("Patterns generated in 'patterns/' folder.")