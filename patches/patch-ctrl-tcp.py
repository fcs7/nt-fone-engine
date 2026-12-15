# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 NTWeb
"""Patches no módulo ctrl_tcp do baresip (modules/ctrl_tcp/ctrl_tcp.c e tcp_netstring.c).

  1. com um cliente conectado, a conexão nova é recusada em vez de substituir a atual;
  2. quadro netstring inválido fecha a conexão;
  3. netstring_read recebe o que resta no buffer (mbuf_get_left), não o fim absoluto (mb->end).

Cada patch confere que o trecho original existe uma única vez: se o baresip mudar,
o build falha em vez de seguir sem o patch.

Uso: python patch-ctrl-tcp.py <caminho do baresip>
"""
import pathlib
import sys

if len(sys.argv) != 2:
    sys.exit(__doc__)
root = pathlib.Path(sys.argv[1])

# ctrl_tcp: com um cliente conectado, a conexão nova é recusada em vez de substituir a atual.
p = root / "modules/ctrl_tcp/ctrl_tcp.c"; s = p.read_text()
a = "\t/* only one connection allowed */\n\tst->tc = mem_deref(st->tc);\n\tst->ns = mem_deref(st->ns);\n"
if s.count(a) != 1: sys.exit("ponto do patch do ctrl_tcp mudou")
p.write_text(s.replace(a, "\t/* only one connection allowed: recusa a nova em vez de substituir a atual */\n\tif (st->tc) {\n\t\ttcp_reject(st->ts);\n\t\treturn;\n\t}\n\n\tst->ns = mem_deref(st->ns);\n"))
# ctrl_tcp: quadro netstring inválido fecha a conexão.
p = root / "modules/ctrl_tcp/tcp_netstring.c"; s = p.read_text()
a = "\t\t\t\tnetstring->mb = mem_deref(netstring->mb);\n\t\t\t}\n\n\t\t\treturn false;\n"
if s.count(a) != 1: sys.exit("ponto do patch do netstring mudou")
p.write_text(s.replace(a, "\t\t\t\tnetstring->mb = mem_deref(netstring->mb);\n\t\t\t\t*errp = EBADMSG;\n\t\t\t\treturn true;\n\t\t\t}\n\n\t\t\treturn false;\n"))
# tcp_netstring: netstring_read recebia o comprimento total do buffer (mb->end) em vez do que resta a partir de pos.
p = root / "modules/ctrl_tcp/tcp_netstring.c"; s = p.read_text()
a = "\t\t\t\tnetstring->mb->end,\n\t\t\t\t(char**)&mb.buf, &len);\n"
if s.count(a) != 1: sys.exit("ponto do patch do netstring_read mudou")
p.write_text(s.replace(a, "\t\t\t\tmbuf_get_left(netstring->mb),\n\t\t\t\t(char**)&mb.buf, &len);\n"))
