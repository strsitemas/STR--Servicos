#!/usr/bin/env python3
"""Ponto de entrada único. Módulos futuros usam o mesmo núcleo."""
from pathlib import Path
import argparse,sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from str_wizard.wc29 import run as run_wc29
from str_wizard.wc30 import run as run_wc30
from str_wizard.wc31 import run as run_wc31
from str_wizard.wc32 import run as run_wc32
from str_wizard.wc33 import run as run_wc33
from str_wizard.wc34 import run as run_wc34
from str_wizard.wc35 import run as run_wc35
from str_wizard.wc36 import run as run_wc36
from str_wizard.wc37 import run as run_wc37

from str_wizard.wc38 import run as run_wc38

from str_wizard.wc39 import run as run_wc39

from str_wizard.wc40 import run as run_wc40

from str_wizard.wc41 import run as run_wc41

from str_wizard.wc42 import run as run_wc42

from str_wizard.wc43 import run as run_wc43

from str_wizard.wc44 import run as run_wc44

from str_wizard.wc45 import run as run_wc45

from str_wizard.wc46 import run as run_wc46

from str_wizard.wc47 import run as run_wc47

from str_wizard.wc48 import run as run_wc48

def main():
    parser=argparse.ArgumentParser(description='STR Wizard Core 1.1.2 — módulos locais e HML')
    parser.add_argument('module',choices=['wc29','wc30','wc31','wc32','wc33','wc34','wc35','wc36','wc37','wc38','wc39','wc40','wc41','wc42','wc43','wc44','wc45','wc46','wc47','wc48'])
    args=parser.parse_args()
    root=Path(__file__).resolve().parents[2]
    logs=Path.home()/'Projetos/str-servicos-logs/wizard-commander'
    return {'wc29':run_wc29,'wc30':run_wc30,'wc31':run_wc31,'wc32':run_wc32,'wc33':run_wc33,'wc34':run_wc34,'wc35':run_wc35,'wc36':run_wc36,'wc37':run_wc37,'wc38':run_wc38,'wc39':run_wc39,'wc40':run_wc40,'wc41':run_wc41,'wc42':run_wc42,'wc43':run_wc43,'wc44':run_wc44,'wc45':run_wc45,'wc46':run_wc46,'wc47':run_wc47,'wc48':run_wc48}[args.module](root,logs)
if __name__=='__main__':sys.exit(main())
