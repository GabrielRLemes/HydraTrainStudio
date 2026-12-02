# Publicar uma versão

## Verificações automáticas

| Workflow | Quando roda | O que verifica |
|---|---|---|
| Desktop smoke (`check.yml`) | Todo push e pull request | Testes de segurança, abertura da interface no Windows e no Linux, análise estática (bandit) e sintaxe dos scripts shell. |
| Installer check (`installer-check.yml`) | Pull requests que alteram o instalador, o launcher ou o `Abrir.ps1` | Compila o instalador e o launcher, instala numa pasta limpa do Windows, abre o app pelos atalhos e reinstala por cima para conferir a atualização. |
| Release (`release.yml`) | Push de uma tag começando por `v` | Repete as verificações, gera os pacotes, testa a instalação no Windows e no Ubuntu e publica a release. |

## Publicar

1. Faça o commit das alterações revisadas e envie o branch.
2. Adicione uma seção no topo de `release/NOTAS.md`. O arquivo inteiro vira o texto da release.
3. Crie e envie a tag, por exemplo `v0.1.0-preview.8`. Tags com hífen são publicadas como pré-lançamento.

A tag identifica a revisão exata usada pelos dois instaladores. Um runner Windows compila os launchers .NET, empacota o código comum e publica o ZIP, os dois instaladores e `SHA256SUMS` nos assets da release. O workflow precisa de permissão de escrita em Contents para criar a release.

## Gerar os pacotes localmente

Em Windows x64, com Python 3.11+ e o compilador do .NET Framework 4.x:

```powershell
$env:GITHUB_REPOSITORY='GabrielRLemes/HydraTrainStudio'
$env:GITHUB_REF_NAME='v0.1.0-preview.8'
python release/build.py
```

Para um pacote de teste sem tag, use `$env:HYDRA_BUILD_TAG='teste-local'` no lugar de `GITHUB_REF_NAME`.

Os arquivos ficam em `dist/`. Antes da publicação, coloque o ZIP ao lado do instalador para uma instalação local. Depois de publicar, basta o instalador da plataforma. A instalação das ferramentas opcionais e dos modelos precisa de internet.

O construtor inclui no pacote apenas o código e os arquivos listados em `release/build.py`. Pastas de usuários, configurações locais, caches, modelos e treinos ficam de fora.
