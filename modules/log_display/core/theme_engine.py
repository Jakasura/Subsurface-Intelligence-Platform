def get_theme(theme: str):
    theme = theme.lower()

    if theme == "dark":
        return {
            "paper_bg": "#111111",
            "plot_bg": "#111111",

            "font_color": "#ffffff",
            "grid_color": "#333333",
            "axis_color": "#aaaaaa",

            "header_bg": "#1a1a1a",
            "header_font": "#ffffff",

            "zone_opacity": 0.25
        }

    return {
        "paper_bg": "#ffffff",
        "plot_bg": "#ffffff",

        "font_color": "#000000",
        "grid_color": "#dddddd",
        "axis_color": "#333333",

        "header_bg": "#f5f5f5",
        "header_font": "#000000",

        "zone_opacity": 0.4
    }