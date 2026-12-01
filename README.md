# YDownload

Aplicação web local para consultar metadados e baixar vídeos, áudios e
playlists do YouTube. Também aceita faixas e playlists públicas do Spotify:
as faixas são localizadas no YouTube e identificadas com metadados do Spotify.

Use o aplicativo somente para conteúdos que você tem autorização para baixar
e respeite os termos de uso e direitos autorais aplicáveis.

## Funcionalidades

- Consulta de título, duração, miniatura e formatos disponíveis antes do
  download.
- Download de vídeos do YouTube em MP4, com qualidade automática ou uma
  resolução disponível.
- Extração de áudio do YouTube em MP3, M4A, FLAC, WAV ou Opus. A seleção de
  bitrate (128, 192 ou 320 kbps) está disponível para MP3.
- Download de playlists do YouTube como arquivo ZIP, com os itens organizados
  em uma pasta.
- Consulta de metadados de faixas e playlists públicas do Spotify. Uma faixa
  é pesquisada no YouTube; o arquivo obtido é identificado com os metadados
  do Spotify. Playlists do Spotify são entregues como ZIP.
- Progresso de download exibido na interface.

## Requisitos

- Python 3.11 ou superior.
- FFmpeg e FFprobe disponíveis no `PATH`. São usados pelo `yt-dlp` para
  extrair/converter áudio e combinar fluxos de vídeo e áudio.
- Acesso à internet para consultar os provedores e baixar conteúdo. A
  interface carrega Tailwind CSS de um CDN.

No Ubuntu ou Debian, instale o FFmpeg com:

```bash
sudo apt update
sudo apt install ffmpeg
```

Confirme que os executáveis estão disponíveis:

```bash
ffmpeg -version
ffprobe -version
```

## Instalação e execução

Na raiz do repositório, em Linux ou macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
flask --app app run --debug
```

Abra <http://127.0.0.1:5000> no navegador. O comando acima inicia o servidor
de desenvolvimento do Flask; não o use como servidor de produção nem exponha
o modo `--debug` publicamente.

No PowerShell do Windows, use:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
flask --app app run --debug
```

## Configuração

As configurações são lidas de variáveis de ambiente e do arquivo `.env` na
raiz do projeto. Consulte [.env.example](.env.example).

| Variável | Padrão | Descrição |
| --- | --- | --- |
| `DOWNLOAD_FOLDER` | `downloads` | Diretório para arquivos concluídos. Caminhos relativos são resolvidos a partir da raiz do projeto. |
| `SECRET_KEY` | vazio | Chave de configuração do Flask, disponível para recursos que precisem de sessões. |

O fluxo atual não requer credenciais OAuth do Spotify ou do Google. Metadados
do Spotify são consultados por meio do FetchTune; o áudio de uma faixa do
Spotify é pesquisado e obtido do YouTube, portanto a correspondência pode não
ser exata.

## Como usar

1. Cole uma URL de vídeo ou playlist do YouTube, ou uma URL de faixa ou
   playlist pública do Spotify.
2. Selecione **Identificar conteúdo** para consultar os metadados.
3. Escolha o tipo de mídia e as opções disponíveis.
4. Inicie o download e aguarde a conclusão. Playlists são entregues como ZIP.

Arquivos são salvos em `DOWNLOAD_FOLDER`. Para playlists, o aplicativo
também mantém a pasta com os itens individuais e cria um arquivo ZIP na pasta
de downloads.

### Fluxo ilustrado

1. Na tela inicial, cole um link do YouTube ou Spotify e selecione
   **Identificar conteúdo**.

   ![Tela inicial do YDownload com o campo para inserir um link](docs/images/ydownload-home.png)

2. Confira os metadados encontrados e escolha o tipo de mídia, formato e
   qualidade. As opções variam conforme o conteúdo.

   ![Prévia do conteúdo identificado e opções de áudio](docs/images/ydownload-metadata-and-options.png)

3. Inicie o download e acompanhe o progresso. Ao concluir, o arquivo é
   transferido pelo navegador.

   ![Download concluído com progresso em 100 por cento](docs/images/ydownload-download-complete.png)

## API HTTP

Todos os endpoints abaixo são servidos pelo mesmo aplicativo Flask.

### Consultar metadados

`POST /api/metadata`

Corpo JSON:

```json
{
  "url": "https://www.youtube.com/watch?v=VIDEO_ID"
}
```

Aceita também URLs de playlists do YouTube e URLs públicas de faixa ou
playlist do Spotify. Em caso de sucesso, responde com `success: true` e
`metadata`; para Spotify, inclui também `provider: "spotify"`.

### Iniciar download

`POST /api/download`

Exemplo de vídeo do YouTube:

```json
{
  "url": "https://www.youtube.com/watch?v=VIDEO_ID",
  "media_type": "video",
  "format": "mp4",
  "quality": "auto"
}
```

Para áudio do YouTube, use `"media_type": "audio"` e um formato de áudio como
`"mp3"`. Para uma faixa ou playlist do Spotify, envie a URL em
`"spotify_url"` e use `"media_type": "audio"`. A resposta de sucesso tem
status HTTP `202` e contém o identificador da tarefa:

```json
{
  "success": true,
  "task": {
    "id": "ID_DA_TAREFA",
    "status": "queued"
  }
}
```

### Consultar progresso e obter o arquivo

- `GET /api/download/progress/<task_id>` retorna o estado da tarefa:
  `queued`, `running`, `completed` ou `failed`.
- `GET /api/download/file/<task_id>` entrega o arquivo como anexo quando a
  tarefa estiver concluída.

Erros da API retornam `success: false` e um objeto `error` com `code` e
`message`. O aplicativo responde com HTTP `400` para dados ou opções inválidas,
`404` quando a tarefa/arquivo não existe, `409` quando o arquivo ainda não
está pronto e `502` quando um provedor externo não consegue fornecer os
metadados.

## Testes

Com as dependências instaladas e o ambiente virtual ativado:

```bash
pytest
```

Os testes cobrem validação de URLs e opções, endpoints, tarefas/progresso,
metadados e serviços de download. Os testes de unidade simulam os serviços
externos; não substituem uma verificação manual de conectividade com YouTube,
Spotify ou FFmpeg.

## Estrutura do projeto

```text
app/
├── routes/       # Páginas e endpoints HTTP
├── services/     # Metadados, tarefas e downloads
├── static/       # CSS, JavaScript e imagens
├── templates/    # Templates Jinja da interface
└── utils/        # Validação e gerenciamento de arquivos
tests/            # Testes automatizados
downloads/        # Diretório padrão de saída (não versionado)
```

## Limitações operacionais

- As tarefas e seus estados ficam em memória. Reiniciar o processo encerra as
  tarefas em andamento e remove o histórico de progresso.
- O executor aceita até duas tarefas de download simultâneas.
- Não há persistência de usuários, OAuth, nem criação/sincronização de
  playlists entre plataformas.
- O `yt-dlp` depende da disponibilidade e das mudanças nos serviços externos;
  uma URL válida pode não estar acessível ou disponível para download.
