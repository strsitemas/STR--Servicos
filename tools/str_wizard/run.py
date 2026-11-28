#!/usr/bin/env python3
"""Ponto de entrada único. Módulos futuros usam o mesmo núcleo."""
from pathlib import Path
import argparse,sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from str_wizard.wc29 import run as run_wc29
from str_wizard.wc30 import run as run_wc30

def main():
    parser=argparse.ArgumentParser(description='STR Wizard Core 1.1 — execução local')
    parser.add_argument('module',choices=['wc29','wc30'])
    args=parser.parse_args()
    root=Path(__file__).resolve().parents[2]
    logs=Path.home()/'Projetos/str-servicos-logs/wizard-commander'
    return (run_wc29 if args.module=='wc29' else run_wc30)(root,logs)
if __name__=='__main__':sys.exit(main())
