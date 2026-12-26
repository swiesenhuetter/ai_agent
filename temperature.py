#
#curl "https://api.open-meteo.com/v1/forecast?latitude=47.467&longitude=8.317&current=temperature_2m"
# returned:
# {"latitude":47.466827,"longitude":8.330291,"generationtime_ms":0.02574920654296875,"utc_offset_seconds":0,"timezone":"GMT","timezone_abbreviation":"GMT","elevation":392.0,"current_units":{"time":"iso8601","interval":"seconds","temperature_2m":"°C"},"current":{"time":"2026-12-25T22:30","interval":900,"temperature_2m":6.6}}
# #
import requests


def get_temperature(latitude: float, longitude: float) -> float:
    """
    Fetches the current temperature for the given latitude and longitude using the Open-Meteo API.

    Args:
        latitude (float): The latitude of the location.
        longitude (float): The longitude of the location.

    Returns:
        float: The current temperature in degrees Celsius.
    """

    url = f"https://api.open-meteo.com/v1/forecast?latitude={latitude}&longitude={longitude}&current_weather=true"
    response = requests.get(url)
    response.raise_for_status()  # Raise an error for bad responses
    data = response.json()
    
    # Extract the current temperature from the response
    current_temperature = data.get("current_weather", {}).get("temperature")
    
    if current_temperature is None:
        raise ValueError("Temperature data not found in the API response.")
    
    return current_temperature


def city_temperature(city: str) -> str:
    """
    Fetches the current temperature for the given city using the Open-Meteo API.
    curl "wttr.in/Gebenstorf?format=%C+%t"
    Mist +5°C
    Args:
        city (str): The name of the city.

    Returns:
        str: The current temperature in degrees Celsius.
    """
    
    url = f"https://wttr.in/{city}?format=%t"
    response = requests.get(url)
    response.raise_for_status()  # Raise an error for bad responses
    temperature_str = response.text.strip()
    
    # Extract the numeric temperature value from the string (e.g., "+5°C" -> 5.0)
    if temperature_str.endswith("°C"):
        temperature_value = float(temperature_str[:-2].replace("+", ""))
        return f"{temperature_value}°C"
    else:
        raise ValueError("Temperature data not found in the API response.")


# test
if __name__ == "__main__":
    print("Testing get_temperature function...")
    latitude = 47.48404663516597
    longitude = 8.240582115125893
    temperature = get_temperature(latitude, longitude)
    print(f"The current temperature at latitude {latitude} and longitude {longitude} is {temperature}°C.")
    place = ["Gebenstorf", "Zurich", "Murmansk"]
    temperature = city_temperature(place[0])
    for p in place:
        temperature = city_temperature(p)
        print(f"The current temperature in {p} is {temperature}.")

