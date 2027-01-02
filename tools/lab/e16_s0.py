# التجربة ١٦: ١٥ بالصياغات الموسّعة والمولَّدة ثم الخط الكامل (محلّل ← ربط ← منفِّذ على الجداول) مع اختبار الامتناع خارج المجال
import os, runpy; os.environ['E15_SEED'] = '0'; os.environ['E15_EXTRA'] = '1'; os.environ['E15_GEN'] = '1'; os.environ['E15_PIPE'] = '1'; runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'e15_program_parser.py'), run_name='__main__')
