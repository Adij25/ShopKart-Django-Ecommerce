from decimal import Decimal
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.conf import settings

from shop.models import Catagory, Product


# Image files are included in media/uploads/catalog_seed. The first 16 are
# individually cropped from a generated studio product-photo sheet; the rest
# are relevant original product photographs supplied with the project.
PRODUCTS = [
    # Electronics (6)
    ("Electronics", "Realme Narzo 50A Smartphone", "realme", 14999, 11999, 18, "A reliable smartphone with a large display, capable camera and long-lasting battery.", "realme_narzo50A.jpg", True),
    ("Electronics", "POCO C31 Smartphone", "POCO", 9999, 7999, 24, "An everyday smartphone designed for smooth calling, browsing and entertainment.", "poco-c31-big.jpg", True),
    ("Electronics", "OPPO K10 Smartphone", "OPPO", 18999, 15999, 12, "A stylish smartphone with a vivid screen and versatile camera features.", "oppo_k10.jpg", True),
    ("Electronics", "Motorola G31 Smartphone", "Motorola", 16999, 13999, 10, "Enjoy a clean smartphone experience with an immersive display.", "motorola-g31-6-128-baby-blue-500x500.webp", True),
    ("Electronics", "Wireless Over-Ear Headphones", "SoundMax", 3999, 2499, 35, "Comfortable over-ear headphones for music, calls and everyday listening.", "wireless-headphones.jpg", True),
    ("Electronics", "Wireless Earbuds with Charging Case", "AudioPro", 2999, 1799, 40, "Compact wireless earbuds with a pocket-sized charging case.", "wireless-earbuds.jpg", True),
    ("Electronics", "RGB Mechanical Keyboard", "KeyCraft", 4999, 3299, 16, "A compact mechanical keyboard with colourful backlighting for work and gaming.", "mechanical-keyboard.jpg", False),
    ("Electronics", "ROG Style Gaming Smartphone", "GameTech", 34999, 29999, 7, "A performance-focused smartphone with a bold gaming-inspired design.", "rogphone5a_1024x1024_653fa79d-8dea-4225-acb7-e7a786db7f9f_1024x.jpg", False),

    # Men's fashion (5)
    ("Men's Fashion", "Men's Casual Blue Jacket", "UrbanWear", 2499, 1799, 22, "A versatile casual jacket that pairs easily with jeans and everyday outfits.", "modern-casual-full-length-handsome-260nw-766681846.webp", True),
    ("Men's Fashion", "Men's Everyday Casual Shirt", "Northline", 1499, 999, 30, "A comfortable everyday shirt with an easy-to-style casual fit.", "young-casual-handsome-man-wearing-260nw-571982731.webp", True),
    ("Men's Fashion", "Classic White Sneakers", "StreetStep", 2999, 1999, 26, "Minimal white lace-up sneakers for casual and smart-casual looks.", "white-sneakers.jpg", True),
    ("Men's Fashion", "Men's Polo T-Shirt", "UrbanWear", 1199, 799, 32, "A soft, easy-care polo T-shirt for daily wear.", "young-casual-handsome-man-wearing-260nw-571982731.webp", False),
    ("Men's Fashion", "Everyday Travel Backpack", "CarryCo", 2199, 1499, 19, "A practical multi-pocket backpack for commuting, college and short trips.", "navy-backpack.jpg", False),

    # Women's fashion (5)
    ("Women's Fashion", "Women's Classic Handbag", "VogueLane", 2999, 2199, 14, "A structured everyday handbag with a spacious main compartment.", "leather-tote.jpg", True),
    ("Women's Fashion", "Women's Casual Fashion Outfit", "StyleStreet", 1999, 1399, 18, "An easy-to-wear casual outfit for everyday occasions.", "fashion.jpg", True),
    ("Women's Fashion", "Women's White Sneakers", "StreetStep", 2799, 1899, 21, "Clean, versatile sneakers designed for comfortable everyday styling.", "white-sneakers.jpg", False),
    ("Women's Fashion", "Women's Everyday Tote Bag", "VogueLane", 1899, 1299, 17, "A roomy tote bag for carrying daily essentials.", "leather-tote.jpg", False),
    ("Women's Fashion", "Classic Black Sunglasses", "SunTheory", 1499, 899, 25, "Timeless black sunglasses for everyday outdoor styling.", "sunglasses.jpg", False),

    # Home & Kitchen (6)
    ("Home & Kitchen", "Stainless Steel Electric Kettle", "HomeEssentials", 2499, 1699, 20, "A modern stainless-steel electric kettle for quick hot water at home.", "electric-kettle.jpg", True),
    ("Home & Kitchen", "Non-Stick Frying Pan", "CookWell", 1599, 1099, 18, "A practical non-stick frying pan for everyday cooking.", "nonstick-pan.jpg", True),
    ("Home & Kitchen", "Decorative Buddha Figurine", "ArtisanHome", 1899, 1299, 11, "A decorative Buddha figurine that adds a calm accent to your living space.", "Home-Sitting-Buddha-Statue.webp", True),
    ("Home & Kitchen", "Decorative Wall Clock", "ArtisanHome", 2499, 1799, 9, "A statement wall clock designed to complement traditional interiors.", "art-plus-store-5-face-copper-decorative-wall-clock-for-home-and-of_x1bLVah.jpg", False),
    ("Home & Kitchen", "Modern Two-Seater Sofa", "CasaLiving", 18999, 14999, 4, "A compact modern sofa for a comfortable living-room setup.", "grey-jute-fk25-limraz-furniture-grey-original-imafmmcaxhkegyzt.webp", False),
    ("Home & Kitchen", "Decorative Table Lamp", "LumaHome", 2199, 1599, 13, "A warm accent lamp for bedside tables and reading corners.", "9011-ob.jpg", False),

    # Beauty & Personal Care (5)
    ("Beauty & Personal Care", "Amber Eau de Parfum", "AromaHouse", 1999, 1399, 24, "A warm amber-inspired fragrance in an elegant glass bottle.", "amber-perfume.jpg", True),
    ("Beauty & Personal Care", "Daily Hydrating Face Cream", "GlowCare", 899, 599, 30, "A daily moisturising cream for a soft, comfortable skin feel.", "moisturizer-cream.jpg", True),
    ("Beauty & Personal Care", "Everyday Skincare Moisturiser", "GlowCare", 699, 449, 28, "A lightweight moisturiser for a simple daily skincare routine.", "moisturizer-cream.jpg", False),
    ("Beauty & Personal Care", "Premium Fragrance Gift Set", "AromaHouse", 2499, 1799, 12, "A fragrance gift option presented in a clean, elegant style.", "amber-perfume.jpg", False),
    ("Beauty & Personal Care", "Personal Care Travel Kit", "GlowCare", 1199, 799, 15, "A convenient personal-care essential set for travel and daily use.", "moisturizer-cream.jpg", False),

    # Books (5)
    ("Books", "The Everyday Reading Collection", "ReadMore", 999, 699, 25, "A curated set of hardcover reads for your personal bookshelf.", "hardcover-books.jpg", True),
    ("Books", "Classic Hardcover Book", "ReadMore", 499, 349, 32, "A classic hardcover edition for readers and collectors.", "books.jpg", False),
    ("Books", "Personal Growth Book", "ReadMore", 599, 399, 20, "A thoughtful read for building positive habits and personal growth.", "books.jpg", False),
    ("Books", "Fiction Paperback", "PageTurner", 399, 279, 28, "An easy-to-carry paperback for your next reading break.", "hardcover-books.jpg", False),
    ("Books", "Giftable Book Set", "PageTurner", 1299, 899, 14, "A colourful book set that makes a thoughtful gift for readers.", "hardcover-books.jpg", False),

    # Sports & Fitness (5)
    ("Sports & Fitness", "Non-Slip Yoga Mat", "FitSpace", 1499, 999, 22, "A textured yoga mat for stretching, yoga and home workouts.", "yoga-mat.jpg", True),
    ("Sports & Fitness", "Hex Dumbbell Pair", "FitSpace", 2499, 1799, 12, "A pair of compact hex dumbbells for strength training at home.", "hex-dumbbells.jpg", True),
    ("Sports & Fitness", "Insulated Steel Water Bottle", "HydraGo", 899, 599, 35, "A reusable stainless-steel bottle for work, workouts and travel.", "steel-bottle.jpg", False),
    ("Sports & Fitness", "Everyday Running Shoes", "StreetStep", 3499, 2499, 16, "Comfortable athletic-style shoes for walking and everyday activity.", "white-sneakers.jpg", False),
    ("Sports & Fitness", "Fitness Hydration Bottle", "HydraGo", 699, 449, 26, "A reusable bottle to keep water close during your workout.", "steel-bottle.jpg", False),

    # Accessories (5)
    ("Accessories", "Classic Stainless Steel Watch", "TimeCraft", 3999, 2799, 14, "A timeless stainless-steel wristwatch with a clean black dial.", "classic-watch.jpg", True),
    ("Accessories", "Everyday Travel Backpack", "CarryCo", 2199, 1499, 20, "A versatile backpack with practical storage for daily essentials.", "navy-backpack.jpg", False),
    ("Accessories", "Black Wayfarer Sunglasses", "SunTheory", 1299, 799, 19, "Classic black-frame sunglasses for a clean everyday look.", "sunglasses.jpg", False),
    ("Accessories", "Compact Wireless Earbuds", "AudioPro", 2499, 1599, 23, "Lightweight wireless earbuds for calls, music and commuting.", "wireless-earbuds.jpg", False),
    ("Accessories", "Leather-Style Tote Bag", "VogueLane", 1799, 1199, 13, "A structured tote for carrying your everyday essentials.", "leather-tote.jpg", False),
]

CATEGORY_DESCRIPTIONS = {
    "Electronics": "Smartphones, audio devices and useful technology for everyday life.",
    "Men's Fashion": "Everyday clothing, footwear and style essentials for men.",
    "Women's Fashion": "Fashion, footwear and accessories for every day and special occasions.",
    "Home & Kitchen": "Practical kitchen essentials and thoughtful home décor.",
    "Beauty & Personal Care": "Fragrance and personal-care essentials for everyday routines.",
    "Books": "Fiction, non-fiction and giftable reads for every kind of reader.",
    "Sports & Fitness": "Useful equipment and accessories for active routines and home workouts.",
    "Accessories": "Finishing touches and practical accessories for everyday use.",
}

CATEGORY_IMAGES = {
    "Electronics": "uploads/catalog_seed/wireless-headphones.jpg",
    "Men's Fashion": "uploads/catalog_seed/white-sneakers.jpg",
    "Women's Fashion": "uploads/catalog_seed/leather-tote.jpg",
    "Home & Kitchen": "uploads/catalog_seed/electric-kettle.jpg",
    "Beauty & Personal Care": "uploads/catalog_seed/amber-perfume.jpg",
    "Books": "uploads/catalog_seed/hardcover-books.jpg",
    "Sports & Fitness": "uploads/catalog_seed/yoga-mat.jpg",
    "Accessories": "uploads/catalog_seed/classic-watch.jpg",
}


class Command(BaseCommand):
    help = "Create or update the ShopKart demo categories and 45 sample products."

    def handle(self, *args, **options):
        media_root = Path(settings.MEDIA_ROOT)
        image_names = {row[7] for row in PRODUCTS}
        missing = sorted(name for name in image_names if not (media_root / "uploads" / "catalog_seed" / name).exists() and not (media_root / "uploads" / name).exists())
        if missing:
            raise CommandError("Missing product image files: " + ", ".join(missing))

        categories = {}
        for name, description in CATEGORY_DESCRIPTIONS.items():
            category, _ = Catagory.objects.get_or_create(
                name=name,
                defaults={"description": description, "status": False},
            )
            changed = []
            if category.status:
                category.status = False
                changed.append("status")
            if not category.description:
                category.description = description
                changed.append("description")
            if not category.image:
                category.image = CATEGORY_IMAGES[name]
                changed.append("image")
            if changed:
                category.save(update_fields=changed)
            categories[name] = category

        created_count = updated_count = 0
        for category_name, name, vendor, original, selling, quantity, description, image_name, trending in PRODUCTS:
            category = categories[category_name]
            image_path = f"uploads/catalog_seed/{image_name}"
            if not (media_root / image_path).exists():
                image_path = f"uploads/{image_name}"
            product, created = Product.objects.update_or_create(
                category=category,
                name=name,
                defaults={
                    "vendor": vendor,
                    "product_image": image_path,
                    "quantity": quantity,
                    "original_price": Decimal(str(original)),
                    "selling_price": Decimal(str(selling)),
                    "description": description,
                    "status": False,
                    "trending": trending,
                },
            )
            created_count += int(created)
            updated_count += int(not created)

        self.stdout.write(self.style.SUCCESS(
            f"ShopKart catalogue ready: {len(categories)} categories, "
            f"{created_count} products created, {updated_count} products updated."
        ))
        self.stdout.write("Existing users, carts, favourites and orders were not deleted.")
