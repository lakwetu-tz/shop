import os
import django
import random
import uuid
from django.utils.text import slugify

# Setup django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'store.settings')
django.setup()

from product.models import Category, Product, Feature, Reviews
from django.contrib.auth.models import User
from core.management.commands.generate_product_images import render_product_image
from django.core.files.base import ContentFile

def populate(n=1000):
    # 1. Create/Get Users for Reviews
    print("Setting up users...")
    users = []
    for i in range(15):
        username = f"engineer_{i}_{random.randint(10, 99)}"
        user, _ = User.objects.get_or_create(username=username, defaults={'email': f"{username}@kamba.com"})
        users.append(user)

    # 2. Create Categories
    print("Setting up categories...")
    categories_data = [
        'Microcontrollers', 'Sensors', 'Displays', 'Power Supply',
        'Passive Components', 'Wireless Modules', 'Robotics', 'Tools',
        'Cables & Connectors', 'Optoelectronics', 'Integrated Circuits', 'Prototyping'
    ]

    categories = []
    for cat_title in categories_data:
        s = slugify(cat_title)
        # Robust get_or_create using slug to avoid IntegrityErrors
        cat, created = Category.objects.get_or_create(slug=s, defaults={'title': cat_title})
        categories.append(cat)

    print(f"Created/Found {len(categories)} categories.")

    # 3. Create Products
    comp_types = ['Resistor', 'Capacitor', 'Module', 'Sensor', 'Board', 'IC', 'Transistor', 'Diode', 'MCU', 'Relay', 'Switch', 'LED']
    brands = ['Kamba', 'Texas Instruments', 'Arduino', 'Raspberry Pi', 'Adafruit', 'SparkFun', 'STMicroelectronics', 'Espressif', 'NXP', 'Microchip']

    print(f"Generating {n} products...")
    for i in range(n):
        brand = random.choice(brands)
        comp = random.choice(comp_types)
        # Adding a short UUID or larger random range to guarantee unique names/slugs
        unique_id = str(uuid.uuid4())[:4].upper()
        name = f"{brand} {comp} {random.randint(100, 9999)}-{unique_id}"

price = random.randint(500, 250000)
        old_price = price + random.randint(500, 50000) if random.random() > 0.4 else None
        stock = random.randint(1, 200)

        product = Product.objects.create(
            name=name,
            description=f"High-performance {name}. Designed for precision engineering. This component features low power consumption and high reliability for both industrial and rapid prototyping applications. Tested in our Kamba labs for stability.",
            price=price,
            old_price=old_price,
            stock=stock,
            category=random.choice(categories),
            tutorial_title=f"Integrating the {name} with your Projects",
            tutorial_content=f"### Getting Started\nThe {name} is a versatile component. To get started, ensure you have a stable {random.randint(3, 12)}V power source. Connect the data lines to your microcontroller's hardware I2C or SPI pins.\n\n### Optimization\nFor best results, use shielded cables and keep wire lengths under 20cm to minimize electromagnetic interference.",
            code_snippet=f"// Sample Initialization for {name}\n#include <Wire.h>\n\nvoid setup() {{\n  Serial.begin(115200);\n  if (myDevice.begin()) {{\n    Serial.println('{name} Online');\n  }}}\n}}\n\nvoid loop() {{\n  float data = myDevice.getData();\n  Serial.print('Value: ');\n  Serial.println(data);\n  delay(1000);\n}}",
            inspiration_text=f"Check out how the Tanzanian Robotics Club used the {name} to build an autonomous field monitor!"
        )

        # 3.5. Generate a branded product image so every product ships with one
        try:
            image_data = render_product_image(product)
            product.image.save('%s.png' % (product.slug or product.id),
                               ContentFile(image_data), save=False)
            product.save(update_fields=['image'])
        except Exception as exc:
            print(f"    Image generation failed for {name}: {exc}")

        # 4. Create Features (Specifications)
        feature_titles = ['Operating Voltage', 'Max Current', 'Communication Interface', 'Temp Range', 'Dimensions', 'Logic Level', 'Resolution']
        for _ in range(random.randint(4, 7)):
            Feature.objects.create(
                product=product,
                title=random.choice(feature_titles),
                content=f"{random.randint(1, 1000)} {random.choice(['mA', 'V', '°C', 'mm', 'Kbps', '%', 'bits'])}"
            )

        # 5. Create Reviews
        for _ in range(random.randint(1, 8)):
            Reviews.objects.create(
                product=product,
                user=random.choice(users),
                stars=random.choice([4, 5, 5, 5]), # Weighting towards better reviews
                content=random.choice([
                    "Great component, exactly what I needed for my project.",
                    "High quality, works perfectly with Arduino.",
                    "Excellent precision for the price point.",
                    "Fast shipping and good packaging. Solid component.",
                    "Datasheet was clear and integration was easy.",
                    "The Kamba team provided great support for this module.",
                    "Very reliable, has been running in my IoT project for weeks now.",
                    "Best version of this sensor I've used so far."
                ])
            )

        if (i + 1) % 100 == 0:
            print(f"Successfully created {i + 1} products with features and reviews...")

if __name__ == '__main__':
    print("--- Starting Massive Data Population (1,000 Products) ---")
    populate(1000)
    print("--- Done! Your database is now populated with thousands of records ---")