import base64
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


def concise_weather(weather: str) -> str:
    if not isinstance(weather, str):
        return "情報なし"
    weather = re.sub(r"\s+", "", weather)
    weather = weather.replace("くもり", "曇り")
    return weather or "情報なし"


def japan_map_svg() -> str:
    svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 520 500">
      <rect width="520" height="500" fill="#F8FCFF" rx="24"/>
      <g stroke="#FFFFFF" stroke-width="3" stroke-linejoin="round">
        <path d="M330 30 L392 52 L420 91 L390 119 L342 101 L315 70 Z" fill="#DDEDF8"/>
        <path d="M342 101 L390 119 L375 156 L339 176 L315 149 Z" fill="#DDEFD9"/>
        <path d="M339 176 L375 156 L367 218 L332 245 L303 219 L315 149 Z" fill="#FFE8C7"/>
        <path d="M303 219 L332 245 L309 286 L273 270 L262 236 Z" fill="#F5DCEA"/>
        <path d="M262 236 L273 270 L232 295 L210 264 L225 220 Z" fill="#E3E2F8"/>
        <path d="M210 264 L232 295 L204 337 L165 317 L181 276 Z" fill="#FADDDD"/>
        <path d="M165 317 L204 337 L157 356 L103 335 L123 300 Z" fill="#D8EDEF"/>
        <path d="M204 337 L238 352 L215 381 L176 372 L157 356 Z" fill="#FFF0B8"/>
        <path d="M123 300 L103 335 L70 361 L40 336 L75 292 Z" fill="#DDEFD9"/>
        <path d="M40 336 L70 361 L55 401 L25 380 Z" fill="#DDEFD9"/>
      </g>
      <g fill="#FFFFFF" opacity=".55">
        <circle cx="108" cy="225" r="7"/><circle cx="92" cy="208" r="5"/>
        <circle cx="78" cy="445" r="5"/><circle cx="99" cy="456" r="4"/>
      </g>
    </svg>"""
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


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

    regions = [
        ("北海道", "016000", 350, 30, 104),
        ("東北", "040000", 323, 145, 92),
        ("関東", "130000", 330, 232, 92),
        ("中部", "230000", 246, 250, 92),
        ("北陸", "160000", 176, 205, 92),
        ("近畿", "270000", 165, 292, 92),
        ("中国", "330000", 73, 300, 92),
        ("四国", "370000", 160, 350, 92),
        ("九州", "400000", 18, 365, 92),
        ("沖縄", "471000", 20, 405, 92),
    ]
    region_summaries = {}
    map_region_controls = {}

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

    def region_button(region_name: str, office_code: str, left: int, top: int, width: int):
        summary = region_summaries.get(office_code)
        if summary is None:
            weather_text = "読み込み中"
            code = None
        else:
            weather_text, code = summary

        icon = (
            ft.Image(
                src=ICON_URL.format(weather_code=code),
                width=30,
                height=24,
                fit=ft.BoxFit.CONTAIN,
                error_content=ft.Text("☁", size=18),
            )
            if code
            else ft.Text("·", size=18, color="#A79AA6")
        )

        button = ft.Container(
            left=left,
            top=top,
            width=width,
            height=86,
            border_radius=18,
            bgcolor="#FFFFFF",
            border=ft.Border.all(1, "#E9DEE2"),
            padding=6,
            shadow=ft.BoxShadow(
                spread_radius=0,
                blur_radius=12,
                color="#DDBCB522",
                offset=ft.Offset(0, 4),
            ),
            ink=True,
            tooltip=f"{region_name}の予報を見る",
            on_click=lambda e, code=office_code, name=region_name: load_forecast(code, name),
            content=ft.Column(
                [
                    ft.Row(
                        [
                            icon,
                            ft.Text(region_name, size=11, weight=ft.FontWeight.BOLD, color="#625E72"),
                        ],
                        alignment=ft.MainAxisAlignment.CENTER,
                        spacing=2,
                    ),
                    ft.Text(
                        weather_text,
                        size=8,
                        color="#8A8797",
                        text_align=ft.TextAlign.CENTER,
                        max_lines=3,
                    ),
                ],
                spacing=0,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        )
        map_region_controls[office_code] = button
        return button

    def show_japan_map():
        map_region_controls.clear()
        region_controls = [
            ft.Container(
                width=520,
                height=500,
                content=ft.Image(
                    src=japan_map_svg(),
                    width=520,
                    height=500,
                    fit=ft.BoxFit.CONTAIN,
                ),
            )
        ]
        region_controls.extend(
            region_button(region_name, office_code, left, top, width)
            for region_name, office_code, left, top, width in regions
        )

        forecast_area.controls = [
            ft.Column(
                [
                    ft.Text(
                        "日本地図から地域をえらぶ",
                        size=24,
                        weight=ft.FontWeight.BOLD,
                        color="#514E63",
                    ),
                    ft.Text(
                        "地図の地域をタップすると、気象庁の予報を表示します",
                        size=13,
                        color="#9994A8",
                    ),
                ],
                spacing=2,
            ),
            ft.Container(
                alignment=ft.Alignment.CENTER,
                content=ft.Container(
                    width=520,
                    height=500,
                    border_radius=24,
                    clip_behavior=ft.ClipBehavior.HARD_EDGE,
                    content=ft.Stack(
                        controls=region_controls,
                        width=520,
                        height=500,
                    ),
                ),
            ),
        ]
        page.update()

    def fetch_region_summary(office_code: str):
        try:
            response = SESSION.get(
                FORECAST_URL.format(code=office_code),
                timeout=15,
            )
            response.raise_for_status()
            forecast_data = response.json()
            weather_series = next(
                (
                    series
                    for series in forecast_data[0]["timeSeries"]
                    if any("weathers" in area or "weatherCodes" in area for area in series.get("areas", []))
                ),
                None,
            )
            if weather_series is None:
                return ("情報なし", None)
            area = weather_series["areas"][0]
            weathers = area.get("weathers", ["情報なし"])
            weather = concise_weather(weathers[0])
            codes = area.get("weatherCodes", [])
            code = str(codes[0]) if codes else None
            return (weather, code)
        except (requests.RequestException, ValueError, KeyError, IndexError, TypeError):
            return ("取得失敗", None)

    def load_map_summaries():
        for _, office_code, _, _, _ in regions:
            region_summaries[office_code] = fetch_region_summary(office_code)
        for office_code, summary in region_summaries.items():
            button = map_region_controls.get(office_code)
            if button is None:
                continue
            weather_text, code = summary
            weather_icon = (
                ft.Image(
                    src=ICON_URL.format(weather_code=code),
                    width=30,
                    height=24,
                    fit=ft.BoxFit.CONTAIN,
                    error_content=ft.Text("☁", size=18),
                )
                if code
                else ft.Text("·", size=18, color="#A79AA6")
            )
            region_name = next(name for name, code_value, _, _, _ in regions if code_value == office_code)
            button.content = ft.Column(
                [
                    ft.Row(
                        [
                            weather_icon,
                            ft.Text(region_name, size=11, weight=ft.FontWeight.BOLD, color="#625E72"),
                        ],
                        alignment=ft.MainAxisAlignment.CENTER,
                        spacing=2,
                    ),
                    ft.Text(
                        weather_text,
                        size=8,
                        color="#8A8797",
                        text_align=ft.TextAlign.CENTER,
                        max_lines=3,
                    ),
                ],
                spacing=0,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            )
        page.update()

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
                        content=ft.IconButton(
                            ft.Icons.ARROW_BACK_ROUNDED,
                            tooltip="地図にもどる",
                            icon_color="#CFA0AD",
                            on_click=lambda e: show_japan_map(),
                        ),
                        padding=ft.Padding.only(right=4),
                    ),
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
                weather_text = concise_weather(weather_text)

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

    show_japan_map()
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
    load_map_summaries()


if __name__ == "__main__":
    ft.run(main)
