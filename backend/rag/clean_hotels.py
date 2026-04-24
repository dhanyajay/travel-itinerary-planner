import pandas as pd
from geopy.geocoders import Nominatim

def clean_hotels(path):
    df = pd.read_csv(path)

    # Drop unwanted index column if exists
    if "Unnamed: 0" in df.columns:
        df = df.drop(columns=["Unnamed: 0"])

    # Rename columns (simplify)
    df = df.rename(columns={
        "Hotel Name": "name",
        "Rating": "rating",
        "Location": "location",
        "Price": "price",
        "City": "city"
    })

    # Clean price (remove commas, quotes)
    df["price"] = (
        df["price"]
        .astype(str)
        .str.replace(",", "")
        .str.replace('"', "")
    )

    # Convert to numeric
    df["price"] = pd.to_numeric(df["price"], errors="coerce")

    # Drop rows with missing price
    df = df.dropna(subset=["price"])

    # Keep only needed columns
    df = df[["name", "city", "price", "rating", "location"]]
    df['lat'], df['lon'] = zip(*df.apply(lambda x: get_coords(x['location'], x['city']), axis=1))

    return df

def get_coords(location, city):
    geolocator = Nominatim(user_agent="travel_app")
    try:
        loc = geolocator.geocode(f"{location}, {city}")
        return loc.latitude, loc.longitude
    except:
        return None, None


if __name__ == "__main__":
    df = clean_hotels("data/hotels.csv")
    print(df.head())