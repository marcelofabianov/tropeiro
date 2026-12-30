# GPU

Mostra o uso da placa de vídeo na janela principal. [Como usar](../../GUIA.md#ver-o-uso-da-gpu).

| Funcionalidade | Como se comporta |
|---|---|
| Carga | Quanto a placa está trabalhando, a cada 2 segundos |
| Memória | Usada e total, somando todos os programas |

## Regras

- Só placas AMD com o driver `amdgpu`. Sem uma, o bloco não aparece.
- Com mais de uma placa, vale a que tem mais memória.
- A memória da placa também entra na [nota dos modelos](instalar-modelos.md#nota-de-0-a-5).

## No código

`infrastructure/gpu.py` e `ui/gpu_group.py`. Leitura testada em `tests/unit/test_readers.py`.
