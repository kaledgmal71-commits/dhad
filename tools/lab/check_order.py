# فحص ساكن لتشغيلات المعمل: يكشف اسمًا يُقرأ في المستوى الأعلى قبل تعريفه (ما كسر التجارب ١٥ و١٦ على المشغّل). لا يدخل في أجسام الدوال لأنها تُحلّ وقت النداء.
import ast, builtins, sys
def check(src):
    tree = ast.parse(src); defined = set(dir(builtins)) | {'__file__', '__name__'}; bad = []
    def targets(n):
        for x in ast.walk(n):
            if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Store): defined.add(x.id)
            elif isinstance(x, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)): defined.add(x.name)
            elif isinstance(x, ast.Import): [defined.add((a.asname or a.name).split('.')[0]) for a in x.names]
            elif isinstance(x, ast.ImportFrom): [defined.add(a.asname or a.name) for a in x.names]
            elif isinstance(x, ast.ExceptHandler) and x.name: defined.add(x.name)
    def loads(n, local=()):
        for x in ast.iter_child_nodes(n):
            if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                for d in x.decorator_list + (x.args.defaults if hasattr(x, 'args') else []): loads(d)
                continue
            if isinstance(x, ast.Lambda): continue
            if isinstance(x, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
                loc = {t.id for g in x.generators for t in ast.walk(g.target) if isinstance(t, ast.Name)}
                for g in x.generators: loads(g.iter, local)
                for c in ast.iter_child_nodes(x):
                    if not isinstance(c, ast.comprehension): loads_node(c, set(local) | loc)
                continue
            loads_node(x, local)
    def loads_node(x, local):
        if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Load) and x.id not in defined and x.id not in local: bad.append((x.lineno, x.id))
        loads(x, local)
    for st in tree.body:
        if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            for d in st.decorator_list + (st.args.defaults if hasattr(st, 'args') else []): loads_node(d, set())
            defined.add(st.name); continue
        if isinstance(st, (ast.For, ast.While, ast.If, ast.With, ast.Try)):
            targets(st); loads_node(st, set()); continue   # الأهداف تُعرَّف أولًا (تقريب متساهل داخل الكتل)
        loads_node(st, set()); targets(st)
    return sorted(set(bad))
if __name__ == '__main__':
    r = 0
    for f in sys.argv[1:]:
        b = check(open(f, encoding='utf-8').read())
        for ln, nm in b: print('%s:%d اسم قبل تعريفه: %s' % (f, ln, nm)); r = 1
    sys.exit(r)
