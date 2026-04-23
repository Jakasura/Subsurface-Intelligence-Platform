def draw_pattern_in_box_manual(fig, box_x0, box_x1, box_y0, box_y1, pattern, color="black"):
    """
    Gambar pattern berulang di dalam box dengan paper coordinates.
    Semua shape pakai xref='paper', yref='paper'
    """

    box_w = box_x1 - box_x0
    box_h = box_y1 - box_y0

    if box_w <= 0 or box_h <= 0:
        return

    # density pattern
    nx = 6
    ny = 5

    dx = box_w / (nx + 1)
    dy = box_h / (ny + 1)

    # -------------------------------------------------
    # dots
    # -------------------------------------------------
    if pattern == "..":
        r_x = box_w * 0.015
        r_y = box_h * 0.06
        for ix in range(1, nx + 1):
            for iy in range(1, ny + 1):
                cx = box_x0 + ix * dx
                cy = box_y0 + iy * dy
                fig.add_shape(
                    type="circle",
                    xref="paper",
                    yref="paper",
                    x0=cx - r_x,
                    x1=cx + r_x,
                    y0=cy - r_y,
                    y1=cy + r_y,
                    line=dict(color=color, width=1),
                    fillcolor=color,
                    layer="above"
                )

    # -------------------------------------------------
    # horizontal lines
    # -------------------------------------------------
    elif pattern == "--":
        for iy in range(1, ny + 1):
            y = box_y0 + iy * dy
            fig.add_shape(
                type="line",
                xref="paper",
                yref="paper",
                x0=box_x0 + 0.04 * box_w,
                x1=box_x1 - 0.04 * box_w,
                y0=y,
                y1=y,
                line=dict(color=color, width=1),
                layer="above"
            )

    # -------------------------------------------------
    # vertical lines
    # -------------------------------------------------
    elif pattern == "||":
        for ix in range(1, nx + 1):
            x = box_x0 + ix * dx
            fig.add_shape(
                type="line",
                xref="paper",
                yref="paper",
                x0=x,
                x1=x,
                y0=box_y0 + 0.05 * box_h,
                y1=box_y1 - 0.05 * box_h,
                line=dict(color=color, width=1),
                layer="above"
            )

    # -------------------------------------------------
    # plus
    # -------------------------------------------------
    elif pattern == "+":
        for ix in range(1, nx):
            for iy in range(1, ny):
                cx = box_x0 + ix * dx
                cy = box_y0 + iy * dy
                lw = box_w * 0.035
                lh = box_h * 0.10

                fig.add_shape(
                    type="line",
                    xref="paper",
                    yref="paper",
                    x0=cx - lw,
                    x1=cx + lw,
                    y0=cy,
                    y1=cy,
                    line=dict(color=color, width=1),
                    layer="above"
                )
                fig.add_shape(
                    type="line",
                    xref="paper",
                    yref="paper",
                    x0=cx,
                    x1=cx,
                    y0=cy - lh,
                    y1=cy + lh,
                    line=dict(color=color, width=1),
                    layer="above"
                )

    # -------------------------------------------------
    # cross
    # -------------------------------------------------
    elif pattern == "x":
        for ix in range(1, nx):
            for iy in range(1, ny):
                cx = box_x0 + ix * dx
                cy = box_y0 + iy * dy
                lx = box_w * 0.03
                ly = box_h * 0.08

                fig.add_shape(
                    type="line",
                    xref="paper",
                    yref="paper",
                    x0=cx - lx,
                    x1=cx + lx,
                    y0=cy - ly,
                    y1=cy + ly,
                    line=dict(color=color, width=1),
                    layer="above"
                )
                fig.add_shape(
                    type="line",
                    xref="paper",
                    yref="paper",
                    x0=cx - lx,
                    x1=cx + lx,
                    y0=cy + ly,
                    y1=cy - ly,
                    line=dict(color=color, width=1),
                    layer="above"
                )

    # -------------------------------------------------
    # grid
    # -------------------------------------------------
    elif pattern == "-/":
        # vertical
        for ix in range(1, nx + 1):
            x = box_x0 + ix * dx
            fig.add_shape(
                type="line",
                xref="paper",
                yref="paper",
                x0=x,
                x1=x,
                y0=box_y0 + 0.05 * box_h,
                y1=box_y1 - 0.05 * box_h,
                line=dict(color=color, width=1),
                layer="above"
            )
        # horizontal
        for iy in range(1, ny + 1):
            y = box_y0 + iy * dy
            fig.add_shape(
                type="line",
                xref="paper",
                yref="paper",
                x0=box_x0 + 0.04 * box_w,
                x1=box_x1 - 0.04 * box_w,
                y0=y,
                y1=y,
                line=dict(color=color, width=1),
                layer="above"
            )

    # -------------------------------------------------
    # dash-bar
    # -------------------------------------------------
    elif pattern == "-|":
        for iy in range(1, ny + 1):
            y = box_y0 + iy * dy
            fig.add_shape(
                type="line",
                xref="paper",
                yref="paper",
                x0=box_x0 + 0.06 * box_w,
                x1=box_x1 - 0.06 * box_w,
                y0=y,
                y1=y,
                line=dict(color=color, width=1),
                layer="above"
            )
        for ix in range(1, nx + 1, 2):
            x = box_x0 + ix * dx
            fig.add_shape(
                type="line",
                xref="paper",
                yref="paper",
                x0=x,
                x1=x,
                y0=box_y0 + 0.08 * box_h,
                y1=box_y1 - 0.08 * box_h,
                line=dict(color=color, width=1),
                layer="above"
            )

    # -------------------------------------------------
    # dot-dash
    # -------------------------------------------------
    elif pattern == "-.":
        # horizontal lines
        for iy in range(1, ny + 1, 2):
            y = box_y0 + iy * dy
            fig.add_shape(
                type="line",
                xref="paper",
                yref="paper",
                x0=box_x0 + 0.08 * box_w,
                x1=box_x1 - 0.08 * box_w,
                y0=y,
                y1=y,
                line=dict(color=color, width=1),
                layer="above"
            )
        # dots
        r_x = box_w * 0.012
        r_y = box_h * 0.05
        for ix in range(1, nx + 1):
            for iy in range(2, ny + 1, 2):
                cx = box_x0 + ix * dx
                cy = box_y0 + iy * dy
                fig.add_shape(
                    type="circle",
                    xref="paper",
                    yref="paper",
                    x0=cx - r_x,
                    x1=cx + r_x,
                    y0=cy - r_y,
                    y1=cy + r_y,
                    line=dict(color=color, width=1),
                    fillcolor=color,
                    layer="above"
                )


import streamlit as st
import plotly.graph_objects as go
from modules.log_display.utils.library_pattern import LITH_LIBRARY


def draw_pattern_in_box_calc(fig, box_x0, box_x1, box_y0, box_y1, hatch, color="black"):
    """
    Draw repeated pattern inside a header box using paper coordinates.
    """
    box_w = box_x1 - box_x0
    box_h = box_y1 - box_y0

    if box_w <= 0 or box_h <= 0 or not hatch:
        return

    nx = 6
    ny = 5
    dx = box_w / (nx + 1)
    dy = box_h / (ny + 1)

    def add_line(x0, x1, y0, y1, width=1):
        fig.add_shape(
            type="line",
            xref="paper",
            yref="paper",
            x0=x0,
            x1=x1,
            y0=y0,
            y1=y1,
            line=dict(color=color, width=width),
            layer="above"
        )

    def add_dot(cx, cy, rx=None, ry=None):
        rx = rx if rx is not None else box_w * 0.012
        ry = ry if ry is not None else box_h * 0.05
        fig.add_shape(
            type="circle",
            xref="paper",
            yref="paper",
            x0=cx - rx,
            x1=cx + rx,
            y0=cy - ry,
            y1=cy + ry,
            line=dict(color=color, width=1),
            fillcolor=color,
            layer="above"
        )

    if hatch == "..":
        for ix in range(1, nx + 1):
            for iy in range(1, ny + 1):
                add_dot(box_x0 + ix * dx, box_y0 + iy * dy)

    elif hatch == "--":
        for iy in range(1, ny + 1):
            y = box_y0 + iy * dy
            add_line(box_x0 + 0.04 * box_w, box_x1 - 0.04 * box_w, y, y)

    elif hatch == "\\":
        for ix in range(1, nx + 1):
            x = box_x0 + ix * dx
            add_line(x, x, box_y0 + 0.05 * box_h, box_y1 - 0.05 * box_h)

    elif hatch == "+":
        for ix in range(1, nx):
            for iy in range(1, ny):
                cx = box_x0 + ix * dx
                cy = box_y0 + iy * dy
                lw = box_w * 0.035
                lh = box_h * 0.10
                add_line(cx - lw, cx + lw, cy, cy)
                add_line(cx, cx, cy - lh, cy + lh)

    elif hatch == "x":
        for ix in range(1, nx):
            for iy in range(1, ny):
                cx = box_x0 + ix * dx
                cy = box_y0 + iy * dy
                lx = box_w * 0.03
                ly = box_h * 0.08
                add_line(cx - lx, cx + lx, cy - ly, cy + ly)
                add_line(cx - lx, cx + lx, cy + ly, cy - ly)

    elif hatch == "-/":
        for ix in range(1, nx + 1):
            x = box_x0 + ix * dx
            add_line(x, x, box_y0 + 0.05 * box_h, box_y1 - 0.05 * box_h)
        for iy in range(1, ny + 1):
            y = box_y0 + iy * dy
            add_line(box_x0 + 0.04 * box_w, box_x1 - 0.04 * box_w, y, y)

    elif hatch == "-|":
        for iy in range(1, ny + 1):
            y = box_y0 + iy * dy
            add_line(box_x0 + 0.06 * box_w, box_x1 - 0.06 * box_w, y, y)
        for ix in range(1, nx + 1, 2):
            x = box_x0 + ix * dx
            add_line(x, x, box_y0 + 0.08 * box_h, box_y1 - 0.08 * box_h)

    elif hatch == "-.":
        for iy in range(1, ny + 1, 2):
            y = box_y0 + iy * dy
            add_line(box_x0 + 0.08 * box_w, box_x1 - 0.08 * box_w, y, y)
        for ix in range(1, nx + 1):
            for iy in range(2, ny + 1, 2):
                add_dot(box_x0 + ix * dx, box_y0 + iy * dy)