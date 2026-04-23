import matplotlib.pyplot as plt

def create_fig(width=5, height=3, dpi=100):
    fig, ax = plt.subplots(figsize=(width, height), dpi=dpi)
    return fig, ax