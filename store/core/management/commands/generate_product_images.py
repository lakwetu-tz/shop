from io import BytesIO
import os
from django.core.management.base import BaseCommand
from django.core.files.base import ContentFile
from PIL import Image, ImageDraw, ImageFont
from product.models import Product

FONT_DIRS = [
    '/System/Library/Fonts/Supplemental',
    '/Library/Fonts',
]
BOLD_FONT = 'Arial Bold.ttf'
REGULAR_FONT = 'Arial.ttf'
WIDTH, HEIGHT = 800, 1000
BG_TOP = (6, 23, 53)
BG_BOTTOM = (11, 31, 80)
ACCENT = (175, 0, 0)
WHITE = (255, 255, 255)


def _find(size, bold=True):
    name = BOLD_FONT if bold else REGULAR_FONT
    for base in FONT_DIRS:
        path = os.path.join(base, name)
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _wrap(draw, text, font, max_width):
    words = text.split()
    lines = []
    current = ''
    for word in words:
        trial = (current + ' ' + word).strip()
        if draw.textlength(trial, font=font) <= max_width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def _vertical_gradient(size, top, bottom):
    img = Image.new('RGB', size)
    draw = ImageDraw.Draw(img)
    w, h = size
    for y in range(h):
        t = y / h
        color = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        draw.line([(0, y), (w, y)], fill=color)
    return img


def render_product_image(product):
    img = _vertical_gradient((WIDTH, HEIGHT), BG_TOP, BG_BOTTOM)
    draw = ImageDraw.Draw(img)

    # subtle circuit accents
    draw.line([(0, HEIGHT - 140), (WIDTH, HEIGHT - 140)], fill=(30, 55, 110), width=2)
    draw.line([(60, 0), (60, HEIGHT)], fill=(30, 55, 110), width=1)
    draw.line([(WIDTH - 60, 0), (WIDTH - 60, HEIGHT)], fill=(30, 55, 110), width=1)
    for x in range(40, WIDTH, 160):
        draw.ellipse([x, HEIGHT - 130, x + 10, HEIGHT - 120], fill=(30, 55, 110))
        draw.rectangle([x + 60, HEIGHT - 130, x + 60 + 80, HEIGHT - 122], fill=(30, 55, 110))

    # header band
    band_font = _find(28, bold=True)
    draw.text((50, 50), 'KAMBA', fill=ACCENT, font=band_font)
    draw.text((50, 92), 'ENGINEERING', fill=WHITE, font=_find(20))

    # big component glyph in center: simple framed box
    box_x, box_y, box_w, box_h = WIDTH // 2 - 240, 260, 480, 420
    draw.rounded_rectangle([box_x, box_y, box_x + box_w, box_y + box_h],
                           radius=24, fill=(255, 255, 255), outline=ACCENT, width=6)
    chip_font = _find(64, bold=True)
    draw.text((WIDTH // 2 - 60, box_y + box_h // 2 - 40), 'IC', fill=BG_TOP, font=chip_font)

    # product name (wrapped)
    name_lines = _wrap(draw, product.name, _find(40, bold=True), WIDTH - 140)
    y = box_y + box_h + 70
    line_h = 48
    max_show = 3
    for line in name_lines[:max_show]:
        draw.text((70, y), line, fill=WHITE, font=_find(40, bold=True))
        y += line_h

    # category chip
    if product.category:
        chip_font = _find(24)
        chip_text = product.category.title
        chip_w = draw.textlength(chip_text, font=chip_font) + 40
        chip_x = 70
        chip_y = y + 14
        draw.rounded_rectangle([chip_x, chip_y, chip_x + chip_w, chip_y + 46],
                               radius=23, fill=ACCENT)
        draw.text((chip_x + 20, chip_y + 8), chip_text, fill=WHITE, font=chip_font)

    # price footer
    if product.price:
        price_font = _find(34, bold=True)
        price_text = 'TZS {:,.0f}'.format(product.price)
        draw.text((70, HEIGHT - 110), price_text, fill=WHITE, font=price_font)

    buf = BytesIO()
    img.save(buf, format='PNG')
    return buf.getvalue()


class Command(BaseCommand):
    help = 'Generate branded high-res placeholder images for products without one'

    def add_arguments(self, parser):
        parser.add_argument('--limit', type=int, default=0,
                            help='Only generate for the first N products without images.')

    def handle(self, *args, **options):
        qs = Product.objects.filter(image='')
        if options['limit']:
            qs = qs[:options['limit']]
        total = qs.count()
        self.stdout.write('Generating images for %d products...' % total)
        done = 0
        for product in qs:
            try:
                data = render_product_image(product)
                filename = '%s.png' % (product.slug or product.id)
                product.image.save(filename, ContentFile(data), save=False)
                product.save(update_fields=['image'])
                done += 1
                if done % 50 == 0:
                    self.stdout.write('  %d/%d' % (done, total))
            except Exception as exc:
                self.stderr.write('  FAILED %s: %s' % (product, exc))
        self.stdout.write(self.style.SUCCESS('Done. %d images generated.' % done))