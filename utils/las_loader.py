import lasio
import pandas as pd
import tempfile
import os

def load_las(uploaded_file):
    # Save uploaded LAS to temporary file
    with tempfile.NamedTemporaryFile(delete=False, suffix=".las") as tmp:
        tmp.write(uploaded_file.getbuffer())
        tmp_path = tmp.name

    # Read LAS from temp file path
    las = lasio.read(tmp_path)

    # Convert to DataFrame
    df = las.df().reset_index()
    depth_col = df.columns[0]

    # Clean up temp file
    os.remove(tmp_path)

    return df, depth_col
