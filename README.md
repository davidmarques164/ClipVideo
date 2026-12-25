# ClipVideo 2

Aplicativo para Windows que organiza links do YouTube e baixa um vídeo por vez. Você pode continuar copiando links enquanto um download está em andamento. **A ordem dos cliques em Baixar define a fila.**

## Instalação no Windows 10 ou 11 (64 bits)

1. No GitHub, selecione **Code → Download ZIP** e extraia a pasta inteira.
2. Abra [Iniciar.cmd](Iniciar.cmd) na pasta extraída.
3. Na primeira execução, aguarde a instalação dos componentes. Se o Python estiver ausente, o programa oferece instalar o Python 3.12 pelo WinGet. Também é possível instalar o [Python para Windows](https://www.python.org/downloads/windows/) de 64 bits com Tcl/Tk e executar o arquivo novamente.

Reserve cerca de 500 MB para os componentes, além do espaço para os vídeos e arquivos temporários. A primeira instalação e os downloads exigem internet. Para abrir o programa novamente, execute **Iniciar.cmd**.

## Como montar a fila

1. Mantenha o ClipVideo aberto, mesmo minimizado. Copie um endereço completo de vídeo ou Shorts com **Ctrl+C**. Você também pode copiar vários links separados por espaços ou quebras de linha.
2. Ao detectar um vídeo novo, a janela aparece sobre as outras por quatro segundos. Para desativar esse comportamento, desmarque **Sobrepor ao detectar**.
3. Selecione **Escolher pasta** e defina a qualidade. O padrão inicial é **Até 1080p**. Há opções de 144p a 2160p e **Melhor disponível**.
4. Clique em **Baixar** ao lado dos vídeos na ordem desejada. Cada um guarda a pasta e a qualidade escolhidas naquele momento.

Por exemplo, se você copiar três aulas e clicar em **Baixar** na terceira e depois na primeira, a terceira começa imediatamente. A primeira aguarda na fila. A segunda permanece na lista até você selecioná-la.

| Controle | O que faz |
| --- | --- |
| **Colar links** | Adiciona os links copiados mesmo com a detecção automática desligada. |
| **Baixar todos** | Acrescenta os itens novos ou cancelados ao fim da fila, na ordem da lista. |
| **Sair da fila** | Retira um vídeo da espera e mantém o link na lista. |
| **Cancelar** | Interrompe o download atual e libera o próximo. Podem sobrar arquivos parciais. |
| **Tentar de novo** | Recoloca um item que falhou no fim da fila. |
| **Abrir pasta** | Abre a pasta do vídeo concluído. |
| **×** ou **Limpar concluídos** | Remove linhas da lista sem excluir os vídeos salvos. |

## Privacidade e limites

- A detecção lê o texto da área de transferência localmente. Desmarque **Detectar links copiados** para usar apenas a entrada manual. A consulta ao YouTube começa quando chega a vez do vídeo na fila.
- Links repetidos do mesmo vídeo aparecem uma única vez. A lista e a fila são descartadas ao fechar o aplicativo. As preferências ficam em `%LOCALAPPDATA%\ClipVideo\config.json`.
- O título aparece ao iniciar o download. Um link de vídeo com playlist baixa apenas o vídeo indicado.
- A qualidade depende dos formatos disponíveis. O progresso pode reiniciar quando o programa passa do vídeo para o áudio. O FFmpeg une as faixas sem recodificá-las.

## Atualização e solução de problemas

Se um download falhar, a fila continua. Tente **Melhor disponível** ou feche o programa e execute [Atualizar.cmd](Atualizar.cmd) para atualizar as dependências. Vídeos privados ou que exigem login podem falhar.

Se a janela não abrir após a instalação, abra o Prompt de Comando na pasta extraída e execute o comando abaixo para ver a mensagem de erro.

```bat
"%LOCALAPPDATA%\ClipVideo\venv\Scripts\python.exe" ClipVideo.py
```

Para remover o programa, exclua a pasta extraída e a pasta de componentes em `%LOCALAPPDATA%\ClipVideo`. Antes, mova os vídeos que tiver salvo dentro dessas pastas.

## Código e dependências

A interface está em [ClipVideo.py](ClipVideo.py) e usa Python com Tkinter. O inicializador prepara um ambiente virtual com [yt-dlp](https://github.com/yt-dlp/yt-dlp), [Deno](https://deno.com/) e [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg).

Use o ClipVideo apenas para conteúdo próprio ou autorizado e respeite os termos da plataforma.
