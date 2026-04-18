"""
embeds.py — Build Discord embeds from NWS weather data.
"""

import discord
from datetime import datetime
from nws import WeatherData


# Weather condition → emoji mapping
CONDITION_EMOJIS = {
    "sunny": "☀️", "clear": "🌙", "mostly clear": "🌙", "partly cloudy": "⛅",
    "mostly cloudy": "🌥️", "cloudy": "☁️", "overcast": "☁️",
    "rain": "🌧️", "showers": "🌦️", "drizzle": "🌦️",
    "thunderstorm": "⛈️", "thunder": "⛈️", "storm": "⛈️",
    "snow": "❄️", "blizzard": "🌨️", "sleet": "🌨️", "ice": "🧊",
    "fog": "🌫️", "haze": "🌫️", "smoke": "🌫️", "dust": "💨",
    "wind": "💨", "breezy": "💨", "windy": "💨",
    "hot": "🌡️", "cold": "🥶", "freezing": "🥶",
    "tornado": "🌪️", "hurricane": "🌀", "tropical": "🌀",
}

ALERT_COLORS = {
    "Tornado Warning": 0xFF0000,
    "Severe Thunderstorm Warning": 0xFF6600,
    "Flash Flood Warning": 0x8B0000,
    "Winter Storm Warning": 0x9B59B6,
    "Blizzard Warning": 0x7D3C98,
    "Hurricane Warning": 0xFF4500,
    "High Wind Warning": 0xF39C12,
    "Freeze Warning": 0x85C1E9,
}


def condition_emoji(short_forecast: str) -> str:
    lower = short_forecast.lower()
    for keyword, emoji in CONDITION_EMOJIS.items():
        if keyword in lower:
            return emoji
    return "🌡️"


def wind_direction_arrow(wind_dir: str) -> str:
    arrows = {
        "N": "↓", "NNE": "↙", "NE": "↙", "ENE": "←",
        "E": "←", "ESE": "↖", "SE": "↖", "SSE": "↑",
        "S": "↑", "SSW": "↗", "SW": "↗", "WSW": "→",
        "W": "→", "WNW": "↘", "NW": "↘", "NNW": "↓",
        "CALM": "•",
    }
    return arrows.get(wind_dir.upper(), "")


def build_forecast_embed(weather: WeatherData, periods: list[dict]) -> discord.Embed:
    """Build a 7-day forecast embed showing high/low per day."""
    loc = weather.location
    city_name = loc.display_name.split(",")[0].strip()
    state = loc.display_name.split(",")[1].strip() if "," in loc.display_name else ""

    embed = discord.Embed(
        title=f"📅 7-Day Forecast — {city_name}, {state}",
        description=f"NWS Office: **{weather.office}**",
        color=0x3498DB,
    )

    i = 0
    days_shown = 0
    while i < len(periods) and days_shown < 7:
        day = periods[i]
        night = periods[i + 1] if i + 1 < len(periods) else None

        if day.get("isDaytime", True):
            high_temp = day.get("temperature", "?")
            high_short = day.get("shortForecast", "")
            high_precip = day.get("probabilityOfPrecipitation", {}).get("value") or 0
            wind_speed = day.get("windSpeed", "")
            wind_dir = day.get("windDirection", "")
            unit = day.get("temperatureUnit", "F")
            day_name = day.get("name", "?")
            day_emoji = condition_emoji(high_short)

            if night and not night.get("isDaytime", True):
                low_temp = night.get("temperature", "?")
                night_precip = night.get("probabilityOfPrecipitation", {}).get("value") or 0
                night_short = night.get("shortForecast", "")
                night_emoji = condition_emoji(night_short)
                precip = max(high_precip, night_precip)
                low_line = f"{night_emoji} **Low: {low_temp}°{unit}** — {night_short}"
                i += 2
            else:
                low_line = ""
                precip = high_precip
                i += 1

            lines = [
                f"{day_emoji} **High: {high_temp}°{unit}** — {high_short}",
            ]
            if low_line:
                lines.append(low_line)
            lines.append(f"🌧️ **{precip}%** chance of rain  |  💨 {wind_speed} {wind_dir}")

            embed.add_field(
                name=f"━━━━━━━━━━━━\n {day_name}",
                value="\n".join(lines),
                inline=False
            )
            days_shown += 1

        else:
            # Night-only period (e.g. "Tonight")
            temp = day.get("temperature", "?")
            unit = day.get("temperatureUnit", "F")
            short = day.get("shortForecast", "")
            precip = day.get("probabilityOfPrecipitation", {}).get("value") or 0
            wind_speed = day.get("windSpeed", "")
            wind_dir = day.get("windDirection", "")
            night_emoji = condition_emoji(short)

            embed.add_field(
                name=f"━━━━━━━━━━━━\n {day.get('name', '?')}",
                value=(
                    f"{night_emoji} **Low: {temp}°{unit}** — {short}\n"
                    f"🌧️ **{precip}%** chance of rain  |  💨 {wind_speed} {wind_dir}"
                ),
                inline=False
            )
            days_shown += 1
            i += 1

    embed.set_footer(text="Data from National Weather Service (weather.gov)")
    return embed


def build_current_embed(weather: WeatherData, periods: list[dict]) -> discord.Embed:
    """Build a current conditions embed from the first hourly period."""
    if not periods:
        return discord.Embed(title="No data available", color=0xFF0000)

    now = periods[0]
    loc = weather.location
    city_name = loc.display_name.split(",")[0].strip()
    state = loc.display_name.split(",")[1].strip() if "," in loc.display_name else ""

    emoji = condition_emoji(now.get("shortForecast", ""))
    temp = now.get("temperature", "?")
    unit = now.get("temperatureUnit", "F")
    wind_speed = now.get("windSpeed", "")
    wind_dir = now.get("windDirection", "")
    humidity = now.get("relativeHumidity", {}).get("value", "?")
    short = now.get("shortForecast", "Unknown")
    prob_precip = now.get("probabilityOfPrecipitation", {}).get("value") or 0

    embed = discord.Embed(
        title=f"{emoji} Current Conditions — {city_name}, {state}",
        description=f"**{short}**",
        color=0x2ECC71,
        timestamp=datetime.utcnow(),
    )
    embed.add_field(name="🌡️ Temperature", value=f"**{temp}°{unit}**", inline=True)
    embed.add_field(name="💧 Humidity", value=f"**{humidity}%**", inline=True)
    embed.add_field(name="💨 Wind", value=f"**{wind_speed} {wind_dir}**", inline=True)
    embed.add_field(name="🌧️ Precip. Chance", value=f"**{prob_precip}%**", inline=True)
    embed.add_field(name="🏢 NWS Office", value=f"**{weather.office}**", inline=True)
    embed.add_field(name="🌐 Timezone", value=f"**{weather.timezone}**", inline=True)
    embed.set_footer(text="Data from National Weather Service (weather.gov) • Hourly data")
    return embed


def build_alerts_embed(weather: WeatherData, alerts: list[dict]) -> discord.Embed:
    """Build a weather alerts embed. Returns a green 'all clear' if no alerts."""
    loc = weather.location
    city_name = loc.display_name.split(",")[0].strip()

    if not alerts:
        embed = discord.Embed(
            title=f"✅ No Active Alerts — {city_name}",
            description="There are currently no active weather alerts for this area.",
            color=0x2ECC71,
            timestamp=datetime.utcnow(),
        )
        embed.set_footer(text="Data from National Weather Service (weather.gov)")
        return embed

    # Use the color of the most severe alert if known
    top_event = alerts[0].get("event", "Weather Alert")
    color = ALERT_COLORS.get(top_event, 0xFF9900)

    embed = discord.Embed(
        title=f"⚠️ {len(alerts)} Active Alert(s) — {city_name}",
        color=color,
        timestamp=datetime.utcnow(),
    )

    for alert in alerts[:5]:  # Cap at 5 to avoid hitting embed limits
        event = alert.get("event", "Unknown Event")
        severity = alert.get("severity", "Unknown")
        certainty = alert.get("certainty", "")
        headline = alert.get("headline", "")
        description = alert.get("description", "No description available.")
        expires = alert.get("expires", "")

        # Trim description to fit Discord embed limits
        short_desc = description[:300] + "..." if len(description) > 300 else description

        field_val = (
            f"**Severity:** {severity} | **Certainty:** {certainty}\n"
            f"{headline}\n\n"
            f"{short_desc}"
        )
        if expires:
            try:
                exp_dt = datetime.fromisoformat(expires.replace("Z", "+00:00"))
                field_val += f"\n\n*Expires: {exp_dt.strftime('%b %d, %Y %I:%M %p UTC')}*"
            except Exception:
                pass

        embed.add_field(name=f"🚨 {event}", value=field_val[:1024], inline=False)

    embed.set_footer(text="Data from National Weather Service (weather.gov)")
    return embed