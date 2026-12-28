"""
Corporate Branding Context Processor for BLUE ORIGIN PRIVATE LIMITED
"""
import os
from core.models import SystemSetting

def korlance_context(request):
    admin_default = os.environ.get('ADMIN_DEFAULT_EMAIL', 'blueoriginhr@gmail.com')
    return {
        'COMPANY_NAME': 'BLUE ORIGIN PRIVATE LIMITED',
        'COMPANY_TAGLINE': 'BUILD TODAY. LEAD TOMORROW.',
        'LOGO_PNG': '/static/images/korlance_logo.png',
        'LOGO_JPG': '/static/images/korlance_logo.jpg',
        'LOGO_HD': '/static/images/korlance_logo_hd.jpg',
        'PRIMARY_PURPLE': '#002080',
        'DEEP_PURPLE': '#001650',
        'ACCENT_LAVENDER': '#18B0F8',
        'LIGHT_LAVENDER': '#F4F8FF',
        'SECONDARY_BLUE': '#0070F8',
        'HOVER_BLUE': '#0056D6',
        'BG_COLOR': '#FFFFFF',
        'SECTION_BG': '#F4F8FF',
        'MAIN_TEXT': '#172B4D',
        'SECONDARY_TEXT': '#334155',
        'BORDER_GREY': '#DCE7F5',
        'FOOTER_NAVY': '#001650',
        'ADMIN_NOTIFICATION_EMAIL': SystemSetting.get_value('ADMIN_NOTIFICATION_EMAIL', admin_default),
    }

