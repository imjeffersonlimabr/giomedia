# GioMedia — carrosséis diários

Arquivos dos carrosséis do @giomediabr (Instagram). A rotina roda todo dia na nuvem (tarefa agendada do Claude) seguindo `ROTINA.md`. Conteúdo em inglês.

- `ROTINA.md`: o passo a passo diário (4 posts: luxury, AI, VIP hospitality, media).
- `render.py`: gera os slides JPG a partir de `posts/AAAA-MM-DD/plan.json` (Python + Pillow, fonte Playfair Display em `fonts/`, logo em `assets/`).
- `imagens.json`: banco de fotos do Pixabay por tema.
- `inspire/`: o post de lançamento (fotos e artes do dono), referência visual.
- `fotos-minhas/`: fotos do dono para usar nos posts.
- `posts/AAAA-MM-DD/`: plano e slides de cada dia (servidos daqui para o Metricool).
- `historico.json`: temas já publicados.
