#!/bin/python3
from ctypes import Array
import os
#
# Complete the 'fetchHotels' function below.
#
# The function is expected to return a STRING.
# The function accepts following parameters:
#  1. STRING_ARRAY hotel_ids
#  2. INTEGER_ARRAY destination_ids
#
import requests
import json
from dataclasses import dataclass, field, asdict
# URL description
# id: acme - Id, name: acme - Name, 
# location:
#   - lat: patagonia - lat, lng: patagonia - lng, address: patagonia - address, acme - City, acme  Country 
# description: paperflies - details
# amenities: paperflies - amenities
# booking_conditions: paperflies - booking_conditions
# images:
#   - rooms: 
#       - link: paperflie - images.rooms.link
#       - description: paperfile - images.rooms.caption
#   - site: 
#       - link: paperflie - images.site.link
#       - description: paperflies - images.rooms.caption
#   - amenities: patagonia - images.amenities

# --- Models ---
@dataclass
class Location:
    lat: float = None
    lng: float = None
    address: str = ""
    city: str = ""
    country: str = ""

@dataclass
class Images:
    rooms: list = field(default_factory=list)
    site: list = field(default_factory=list)
    amenities: list = field(default_factory=list)
    
@dataclass
class Amenities:
    general: list = field(default_factory=list)
    room: list = field(default_factory=list)
    
@dataclass
class Hotel:
    id: str
    destination_id: int
    name: str = ""
    location: Location = field(default_factory=Location)
    description: str = ""
    amenities: list = field(default_factory=list)
    images: Images = field(default_factory=Images)
    booking_conditions: list = field(default_factory=list)


# --- Parsers ---
class BaseSupplier:
    def endpoint(self) -> str:
        raise NotImplementedError

    def parse(self, obj: dict) -> Hotel:
        raise NotImplementedError

    def fetch(self) -> list:
        try:
            resp = requests.get(self.endpoint())
            if resp.status_code == 200:
                raw_data = resp.json()               
                if isinstance(raw_data, list):
                    return [self.parse(dto) for dto in raw_data if isinstance(dto, dict)]
        except Exception as e:
            print(f"Error fetching data from {self.endpoint()}: {e}")
        return []

class Acme(BaseSupplier):
    def endpoint(self):
        return 'https://5f2be0b4ffc88500167b85a0.mockapi.io/suppliers/acme'

    def parse(self, dto: dict) -> Hotel:
        return Hotel(
            id=str(dto.get('Id', '')).strip(),
            destination_id=int(dto.get('DestinationId')) if str(dto.get('DestinationId', '')).isdigit() else 0,
            name=str(dto.get('Name', '')).strip(),
            location=Location(
                lat=dto.get('Latitude'),
                lng=dto.get('Longitude'),
                address=str(dto.get('Address', '')).strip(),
                city=str(dto.get('City', '')).strip(),
                country=str(dto.get('Country', '')).strip()
            ),
            description=str(dto.get('Description', '')).strip(),
        )

class Patagonia(BaseSupplier):
    def endpoint(self):
        return 'https://5f2be0b4ffc88500167b85a0.mockapi.io/suppliers/patagonia'

    def parse(self, dto: dict) -> Hotel:
        images = Images()
        imgs_data = dto.get('images') or {}
        
        if isinstance(imgs_data, dict):
            images.amenities = [
                {'link': img.get('url', ''), 'description': img.get('description', '')} 
                for img in (imgs_data.get('amenities') or []) if isinstance(img, dict)
            ]
            
        return Hotel(
            id=str(dto.get('id', '')).strip(),
            destination_id=int(dto.get('destination')) if str(dto.get('destination', '')).isdigit() else 0,
            name=str(dto.get('name', '')).strip(),
            location=Location(
                lat=dto.get('lat'),
                lng=dto.get('lng'),
                address=str(dto.get('address', '')).strip()
            ),
            description=str(dto.get('info', '')).strip(),
            images=images
        )

class Paperflies(BaseSupplier):
    def endpoint(self):
        return 'https://5f2be0b4ffc88500167b85a0.mockapi.io/suppliers/paperflies'

    def parse(self, dto: dict) -> Hotel:
        images = Images()
        imgs_data = dto.get('images') or {}
        
        if isinstance(imgs_data, dict):
            images.rooms = [
                {'link': img.get('link', ''), 'description': img.get('caption', '')} 
                for img in (imgs_data.get('rooms') or []) if isinstance(img, dict)
            ]
            images.site = [
                {'link': img.get('link', ''), 'description': img.get('caption', '')} 
                for img in (imgs_data.get('site') or []) if isinstance(img, dict)
            ]
            
        loc_data = dto.get('location') or {}
        if not isinstance(loc_data, dict): 
            loc_data = {}

        amenities = dto.get('amenities') or {}
        if isinstance(amenities, dict):
            amenities.general = amenities.get('general') if isinstance(amenities.get('general'), list) else []
            amenities.room = amenities.get('room') if isinstance(amenities.get('room'), list) else []

        return Hotel(
            id=str(dto.get('hotel_id', '')).strip(),
            destination_id=int(dto.get('destination_id')) if str(dto.get('destination_id', '')).isdigit() else 0,
            name=str(dto.get('hotel_name', '')).strip(),
            location=Location(
                address=str(loc_data.get('address', '')).strip(),
                country=str(loc_data.get('country', '')).strip()
            ),
            description=str(dto.get('details', '')).strip(),
            amenities=amenities,
            images=images,
            booking_conditions=[c.strip() for c in (dto.get('booking_conditions') or []) if isinstance(c, str) and c.strip()]
        )


# --- Core Logic ---
class HotelsService:
    def __init__(self):
        self.hotels_map = {}

    def merge_and_save(self, all_supplier_data: list[Hotel]):
        for hotel in all_supplier_data:
            if not hotel.id:
                continue
            
            if hotel.id not in self.hotels_map:
                self.hotels_map[hotel.id] = hotel
            else:
                self.hotels_map[hotel.id] = self._merge_strategies(self.hotels_map[hotel.id], hotel)

    def _merge_strategies(self, h1: Hotel, h2: Hotel) -> Hotel:
        # Get the name with the longest length (assuming it's more complete)
        best_name = h1.name if len(h1.name) > len(h2.name) else h2.name
        best_desc = h1.description if len(h1.description) > len(h2.description) else h2.description
        
        # Fallback location data
        loc = Location(
            lat=h1.location.lat if h1.location.lat is not None else h2.location.lat,
            lng=h1.location.lng if h1.location.lng is not None else h2.location.lng,
            address=h1.location.address if len(h1.location.address) > len(h2.location.address) else h2.location.address,
            city=h1.location.city if len(h1.location.city) > len(h2.location.city) else h2.location.city,
            country=h1.location.country if len(h1.location.country) > len(h2.location.country) else h2.location.country,
        )
        
                
        cleaned_conds = []
        seen_conds = set()
        for c in (h1.booking_conditions + h2.booking_conditions):
            if c not in seen_conds and c:
                seen_conds.add(c)
                cleaned_conds.append(c.strip())

        def deduplicate_images(img_list1, img_list2):
            res = []
            seen_links = set()
            for img in (img_list1 + img_list2):
                link = img.get('link', '')
                if link and link not in seen_links:
                    seen_links.add(link)
                    res.append(img)
            return res

        imgs = Images(
            rooms=deduplicate_images(h1.images.rooms, h2.images.rooms),
            site=deduplicate_images(h1.images.site, h2.images.site),
            amenities=deduplicate_images(h1.images.amenities, h2.images.amenities)
        )
        
        return Hotel(
            id=h1.id,
            destination_id=h1.destination_id or h2.destination_id,
            name=best_name,
            location=loc,
            description=best_desc,
            amenities=h1.amenities if len(h1.amenities) > len(h2.amenities) else h2.amenities,
            images=imgs,
            booking_conditions=cleaned_conds
        )

    def find(self, hotel_ids: list, destination_ids: list) -> list:
        # Sanitize input trước khi query
        valid_h = {str(x).strip() for x in hotel_ids if x and str(x).strip().lower() != 'none'}
        valid_d = {int(x) for x in destination_ids if x and str(x).strip().isdigit()}
        
        results = []
        for hotel in self.hotels_map.values():
            match_h = (hotel.id in valid_h) if valid_h else True
            match_d = (hotel.destination_id in valid_d) if valid_d else True
            
            if match_h and match_d:
                results.append(hotel)
                
        return results


def fetchHotels(hotel_ids, destination_ids):
    suppliers = [Acme(), Patagonia(), Paperflies()]

    # Get raw data
    all_supplier_data = []
    for supp in suppliers:
        all_supplier_data.extend(supp.fetch())

    # Process data
    svc = HotelsService()
    svc.merge_and_save(all_supplier_data)

    filtered_hotels = svc.find(hotel_ids, destination_ids)

    # Cast from dataclass to dict
    result_dicts = [asdict(h) for h in filtered_hotels]

    return json.dumps(result_dicts, indent=2, ensure_ascii=False)


if __name__ == '__main__':
    # Test case chuẩn
    hotel_ids = []
    destination_ids = []

    result = fetchHotels(hotel_ids, destination_ids)
    print(result)