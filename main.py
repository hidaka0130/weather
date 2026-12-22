import re

import flet as ft
import requests

AREA_URL = "https://www.jma.go.jp/bosai/common/const/area.json"
FORECAST_URL = "https://www.jma.go.jp/bosai/forecast/data/forecast/{code}.json"
ICON_URL = "https://www.jma.go.jp/bosai/forecast/img/{weather_code}.svg"

SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "weather-app/1.0"})


def format_date(value: str) -> str:
    match = re.match(r"(\d{4})-(\d{2})-(\d{2})", value)
    if not match:
        return value
    year, month, day = match.groups()
    return f"{year}/{month}/{day}"


def main(page: ft.Page):
    page.title = "ぽかぽか天気予報"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 0
    page.bgcolor = "#FFF9F5"
    page.window.width = 1100
    page.window.height = 760
    page.window.min_width = 720
    page.window.min_height = 560

    try:
        area_response = SESSION.get(AREA_URL, timeout=15)
        area_response.raise_for_status()
        area_data = area_response.json()
        centers = area_data["centers"]
        offices = area_data["offices"]
    except (requests.RequestException, ValueError, KeyError) as exc:
        page.add(
            ft.Container(
                expand=True,
                alignment=ft.Alignment.CENTER,
                content=ft.Text(
                    f"地域リストを読み込めませんでした\n{exc}",
                    text_align=ft.TextAlign.CENTER,
                    color="#C75B7A",
                ),
            )
        )
        page.update()
        return

    forecast_area = ft.Column(
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        spacing=16,
    )

    def show_message(text: str, color: str = "#6F7187"):
        forecast_area.controls = [
            ft.Container(
                expand=True,
                alignment=ft.Alignment.CENTER,
                padding=32,
                content=ft.Column(
                    [
                        ft.Text("☁", size=44),
                        ft.Text(text, size=16, color=color, text_align=ft.TextAlign.CENTER),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=12,
                ),
            )
        ]
        page.update()

    show_message("左のリストから地域を選んでください")

    def load_forecast(office_code: str, office_name: str):
        forecast_area.controls = [
            ft.Container(
                expand=True,
                alignment=ft.Alignment.CENTER,
                content=ft.Column(
                    [
                        ft.ProgressRing(color="#F4A6B8", width=42, height=42),
                        ft.Text("天気を確認中…", color="#8A8797"),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=12,
                ),
            )
        ]
        page.update()

        try:
            response = SESSION.get(
                FORECAST_URL.format(code=office_code),
                timeout=15,
            )
            response.raise_for_status()
            forecast_data = response.json()
        except (requests.RequestException, ValueError) as exc:
            show_message(f"予報を読み込めませんでした\n{exc}", "#C75B7A")
            return

        try:
            first_report = forecast_data[0]
            time_series = first_report["timeSeries"]
            weather_series = next(
                (
                    series
                    for series in time_series
                    if any("weathers" in area or "weatherCodes" in area for area in series.get("areas", []))
                ),
                None,
            )
            if weather_series is None:
                raise KeyError("天気データが見つかりません")

            time_defines = weather_series.get("timeDefines", [])
            weather_areas = weather_series.get("areas", [])
        except (IndexError, KeyError, TypeError) as exc:
            show_message(f"予報の形式を読み取れませんでした\n{exc}", "#C75B7A")
            return

        forecast_area.controls = [
            ft.Row(
                [
                    ft.Container(
                        width=54,
                        height=54,
                        border_radius=27,
                        bgcolor="#FFE3EA",
                        alignment=ft.Alignment.CENTER,
                        content=ft.Text("☀", size=28),
                    ),
                    ft.Column(
                        [
                            ft.Text(
                                office_name,
                                size=26,
                                weight=ft.FontWeight.BOLD,
                                color="#514E63",
                            ),
                            ft.Text(
                                f"{first_report.get('publishingOffice', '気象庁')} 発表",
                                size=12,
                                color="#9994A8",
                            ),
                        ],
                        spacing=2,
                        expand=True,
                    ),
                ],
                spacing=14,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            ft.Container(
                height=1,
                bgcolor="#F1E7E2",
                margin=ft.Margin.only(top=2, bottom=2),
            ),
        ]

        for weather_area in weather_areas:
            area_name = weather_area.get("area", {}).get("name", "地域")
            weathers = weather_area.get("weathers", [])
            weather_codes = weather_area.get("weatherCodes", [])
            cards = []

            for index, weather_text in enumerate(weathers):
                date_value = time_defines[index] if index < len(time_defines) else f"日目 {index + 1}"
                date_text = format_date(date_value)
                code = weather_codes[index] if index < len(weather_codes) else None

                icon = (
                    ft.Image(
                        src=ICON_URL.format(weather_code=code),
                        width=84,
                        height=68,
                        fit=ft.BoxFit.CONTAIN,
                        error_content=ft.Text("☁", size=38),
                    )
                    if code
                    else ft.Text("☁", size=38)
                )

                cards.append(
                    ft.Container(
                        col={"sm": 12, "md": 6, "lg": 4},
                        content=ft.Container(
                            bgcolor="#FFFFFF",
                            border=ft.Border.all(1, "#F0E5E1"),
                            border_radius=24,
                            padding=16,
                            shadow=ft.BoxShadow(
                                spread_radius=0,
                                blur_radius=16,
                                color="#DDBCB522",
                                offset=ft.Offset(0, 5),
                            ),
                            content=ft.Column(
                                [
                                    ft.Text(
                                        date_text,
                                        size=13,
                                        weight=ft.FontWeight.BOLD,
                                        color="#A79AA6",
                                    ),
                                    ft.Container(
                                        height=72,
                                        alignment=ft.Alignment.CENTER,
                                        content=icon,
                                    ),
                                    ft.Text(
                                        weather_text,
                                        size=14,
                                        color="#514E63",
                                        text_align=ft.TextAlign.CENTER,
                                        height=42,
                                    ),
                                ],
                                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                spacing=6,
                            ),
                        ),
                    )
                )

            forecast_area.controls.append(
                ft.Container(
                    bgcolor="#FFF1F4",
                    border_radius=16,
                    padding=ft.Padding.symmetric(horizontal=14, vertical=8),
                    content=ft.Text(area_name, size=16, weight=ft.FontWeight.BOLD, color="#7A6171"),
                )
            )
            forecast_area.controls.append(
                ft.ResponsiveRow(controls=cards, run_spacing=12, spacing=12)
            )

        page.update()

    expansion_tiles = []
    for center_code, center_info in centers.items():
        child_tiles = []
        for office_code in center_info.get("children", []):
            if office_code not in offices:
                continue
            office_name = offices[office_code]["name"]
            child_tiles.append(
                ft.ListTile(
                    title=ft.Text(office_name, color="#5F5B70", size=13),
                    leading=ft.Icon(ft.Icons.PUSH_PIN_OUTLINED, size=16, color="#CFA0AD"),
                    content_padding=ft.Padding.symmetric(horizontal=8),
                    shape=ft.RoundedRectangleBorder(radius=14),
                    on_click=lambda e, code=office_code, name=office_name: load_forecast(code, name),
                )
            )

        if child_tiles:
            expansion_tiles.append(
                ft.ExpansionTile(
                    title=ft.Text(center_info["name"], weight=ft.FontWeight.BOLD, color="#625E72"),
                    controls=child_tiles,
                    collapsed_icon_color="#CFA0AD",
                    icon_color="#CFA0AD",
                )
            )

    sidebar = ft.Container(
        width=280,
        bgcolor="#FFF5F7",
        border=ft.Border.only(right=ft.BorderSide(1, "#F2E5E4")),
        padding=ft.Padding.only(top=12),
        content=ft.Column(
            [
                ft.Container(
                    padding=ft.Padding.only(left=16, right=16, bottom=8),
                    content=ft.Text("地域をえらぶ", size=13, weight=ft.FontWeight.BOLD, color="#A88491"),
                ),
                ft.ListView(controls=expansion_tiles, expand=True, padding=8),
            ],
            expand=True,
        ),
    )

    page.add(
        ft.Container(
            expand=True,
            gradient=ft.LinearGradient(
                begin=ft.Alignment.TOP_LEFT,
                end=ft.Alignment.BOTTOM_RIGHT,
                colors=["#FFFDFB", "#FFF7FA"],
            ),
            content=ft.Column(
                [
                    ft.Container(
                        height=72,
                        padding=ft.Padding.symmetric(horizontal=24),
                        bgcolor="#FFFFFF",
                        border=ft.Border.only(bottom=ft.BorderSide(1, "#F2E5E4")),
                        content=ft.Row(
                            [
                                ft.Container(
                                    width=42,
                                    height=42,
                                    border_radius=21,
                                    bgcolor="#FFE3EA",
                                    alignment=ft.Alignment.CENTER,
                                    content=ft.Text("☁", size=24),
                                ),
                                ft.Text(
                                    "ぽかぽか天気予報",
                                    size=21,
                                    weight=ft.FontWeight.BOLD,
                                    color="#625E72",
                                ),
                            ],
                            spacing=12,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                    ),
                    ft.Row(
                        [sidebar, ft.Container(content=forecast_area, expand=True, padding=24)],
                        expand=True,
                        spacing=0,
                    ),
                ],
                expand=True,
                spacing=0,
            ),
        )
    )


if __name__ == "__main__":
    ft.run(main)
