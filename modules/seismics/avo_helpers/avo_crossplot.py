import numpy as np
import plotly.graph_objects as go


# =====================================================
# COLORS
# =====================================================

AVO_CLASS_COLORS = {

    0: "gray",

    1: "#1f77b4",   # blue

    2: "#2ca02c",   # green

    3: "#d62728",   # red

    4: "#ff7f0e",   # orange

    5: "#9467bd"    # purple Class IIp

}


AVO_CLASS_LABELS = {

    0: "Unclassified",

    1: "Class I",

    2: "Class II",

    3: "Class III",

    4: "Class IV",

    5: "Class IIp"

}


# =====================================================
# MAIN CROSSPLOT
# =====================================================

def plot_avo_crossplot(

    A,
    B,
    class_map=None,
    fluid_factor=None,
    show_density=False,
    show_fluid_line=True,
    title="AVO Crossplot (Intercept vs Gradient)"

):


    A = np.asarray(A).ravel()

    B = np.asarray(B).ravel()


    fig = go.Figure()


    # =====================================================
    # PLOT POINTS
    # =====================================================

    if class_map is None:


        fig.add_trace(go.Scatter(

            x=A,

            y=B,

            mode="markers",

            marker=dict(

                size=6,

                color="black",

                opacity=0.5

            ),

            name="Samples"

        ))


    else:


        class_map = np.asarray(class_map).ravel()


        for cls in np.unique(class_map):


            mask = class_map == cls


            fig.add_trace(go.Scatter(

                x=A[mask],

                y=B[mask],

                mode="markers",

                marker=dict(

                    size=7,

                    color=AVO_CLASS_COLORS.get(cls),

                    opacity=0.7

                ),

                name=AVO_CLASS_LABELS.get(cls)

            ))


    # =====================================================
    # ZERO LINES
    # =====================================================

    xmin = float(np.nanmin(A))

    xmax = float(np.nanmax(A))

    ymin = float(np.nanmin(B))

    ymax = float(np.nanmax(B))


    fig.add_shape(

        type="line",

        x0=xmin,
        x1=xmax,

        y0=0,
        y1=0,

        line=dict(color="black", dash="dot")

    )


    fig.add_shape(

        type="line",

        x0=0,
        x1=0,

        y0=ymin,
        y1=ymax,

        line=dict(color="black", dash="dot")

    )


    # =====================================================
    # FLUID FACTOR LINE
    # =====================================================

    if show_fluid_line:


        x = np.linspace(xmin, xmax, 100)

        y = 0.5 * x


        fig.add_trace(go.Scatter(

            x=x,

            y=y,

            mode="lines",

            line=dict(

                color="black",

                dash="dash"

            ),

            name="Fluid Factor Line"

        ))


    # =====================================================
    # LAYOUT
    # =====================================================

    fig.update_layout(

        title=title,

        xaxis_title="Intercept (A)",

        yaxis_title="Gradient (B)",

        template="plotly_white",

        height=600,

        legend_title="AVO Class"

    )


    return fig



# =====================================================
# BACKWARD COMPATIBILITY
# =====================================================

def avo_crossplot(

    A,
    B,
    avo_class=None,
    title=None

):

    return plot_avo_crossplot(

        A=A,

        B=B,

        class_map=avo_class,

        title=title or "AVO Crossplot"

    )
