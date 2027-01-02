# التجربة ١٥ بصياغات يدوية موسّعة ومولَّدة وبذرة 1 (غلاف يضبط البيئة ثم يشغّل e15_program_parser.py)
import os, runpy; os.environ['E15_SEED'] = '1'; os.environ['E15_EXTRA'] = '1'; os.environ['E15_GEN'] = '1'; runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'e15_program_parser.py'), run_name='__main__')
