# Puts control.html into sub_control/page.h, the copy that the boards serve. Run after changing control.html.
import os
here = os.path.dirname(os.path.abspath(__file__))
html = open(os.path.join(here, 'control.html'), encoding='utf-8').read()
assert ')HTML"' not in html
open(os.path.join(here, 'sub_control', 'page.h'), 'w', encoding='utf-8', newline='\n').write(
    '// Made from ../control.html by ../make_page.py: change that file, not this one.\n#pragma once\nconst char PAGE[] = R"HTML(' + html + ')HTML";\n')
