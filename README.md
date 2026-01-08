# Documentação: Extrator de Frames Multi-processado

Este script Python realiza a extração eficiente de frames de vídeos utilizando processamento paralelo e a ferramenta **FFmpeg**.

## ⚙️ Funcionamento Geral

O script varre o diretório local em busca de arquivos de vídeo, analisa suas propriedades técnicas (resolução, FPS, duração) e utiliza múltiplos núcleos do processador para extrair capturas de tela em intervalos de tempo definidos.

---

## 🛠️ Dependências Necessárias

1.  **Python 3.7+**
2.  **FFmpeg & FFprobe**: Devem estar instalados e configurados no PATH do sistema.
    * `ffmpeg`: Para a extração dos frames.
    * `ffprobe`: Para a leitura dos metadados dos vídeos.

---

## 🏗️ Estrutura do Código

### 1. Classes de Dados (`Dataclasses`)
* **`VideoMetadata`**: Armazena informações do vídeo como largura, altura, FPS e duração total.
* **`ExtractionTask`**: Objeto que encapsula os parâmetros de uma única tarefa de extração (caminho, timestamp, saída, qualidade).

### 2. Classe Principal: `FrameExtractor`
* **`get_video_metadata()`**: Utiliza o `ffprobe` para retornar detalhes técnicos do arquivo.
* **`_extract_single_frame()`**: Método estático que executa o comando de extração. Ele usa o parâmetro `-ss` (seek) antes do input (`-i`) para garantir velocidade na localização do frame.
* **`process_video()`**: 
    * Calcula todos os timestamps necessários com base no intervalo definido.
    * Utiliza `ProcessPoolExecutor` para gerenciar a execução paralela das tarefas, otimizando o uso da CPU.

---

## 🚀 Como Utilizar

1.  **Configuração de Intervalo**:
    No bloco `main()`, altere a variável `INTERVAL_MS` para o intervalo desejado (ex: `1000.0` para 1 frame por segundo).
    
2.  **Execução**:
    Coloque o script na mesma pasta dos vídeos e execute:
    ```bash
    python seu_script.py
    ```

3.  **Saída**:
    Os frames serão organizados na pasta `frames_output/`, subcategorizados pelo nome de cada arquivo de vídeo encontrado.

---

## 📊 Configurações Técnicas de Extração

| Parâmetro | Descrição | Comando FFmpeg Equivalente |
| :--- | :--- | :--- |
| **Quality** | Qualidade do JPEG (2 é alta, 31 é baixa). | `-q:v` |
| **Seek** | Localização precisa do milissegundo. | `-ss` |
| **Workers** | Quantidade de processos simultâneos. | Baseado em `cpu_count()` |

## 📝 Logs
O sistema gera um arquivo chamado `frame_extraction.log`. Caso ocorra algum erro na leitura do vídeo ou na permissão de escrita, o log detalhará o motivo sem interromper o processamento dos demais vídeos.
