# Snapshot locale PoC · williamdocarmo/lab-porta-na-mensagem

- URL originale: https://github.com/williamdocarmo/lab-porta-na-mensagem
- Preso il: 2026-12-25
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# Laboratório: a porta na mensagem de erro

Material do vídeo do canal [Cibersegurança.org](https://www.youtube.com/@cibersegurancaorg) sobre o caso anacron (CVE-2026-159651).

O programa daqui é **inofensivo**: ele não executa comandos, não usa a rede, não pede root e só lê arquivos da própria pasta. Se a "porta" abrir, aparece uma frase na tela. Não é o código do anacron e não serve contra ele.

## O que tem aqui

| Arquivo | Para que serve |
|---|---|
| `agenda-limpa.c` | uma agenda de tarefas que confere o selo (SHA-256) de cada arquivo |
| `agenda-adulterada.c` | a mesma agenda, com a fechadura escondida no exemplo da mensagem de erro |
| `selo.h` | SHA-256 e base64, usados pelas duas |
| `cursor.py` | mostra a mensagem de erro sendo lida linha a linha |
| `procurar.py` | procura textos com cara de selo escondido em programas e códigos |
| `sorteio.c` | mostra que um sorteio com a mesma semente repete a sequência |
| `montar.sh` | compila tudo e cria os arquivos de teste |

Você precisa de um compilador C e do Python 3. Testado no macOS e no Debian 13.

## Passo a passo

```sh
./montar.sh

# 1. compare as duas versões
diff agenda-limpa.c agenda-adulterada.c

# 2. a mensagem de erro que carrega a fechadura
./agenda-limpa ruim.conf
./agenda-adulterada ruim.conf

# 3. veja a mensagem ser lida linha a linha
./agenda-adulterada ruim.conf | python3 cursor.py

# 4. arquivo errado e arquivo certo: uma letra de diferença
cp recado-errado.txt recado.txt && ./agenda-adulterada agenda.conf
cp recado-certo.txt  recado.txt && ./agenda-adulterada agenda.conf

# 5. cace o truque
python3 procurar.py agenda-limpa
python3 procurar.py agenda-adulterada

# 6. sorteio que se repete
./sorteio
```

No passo 4, conte as tarefas da lista: com a porta aberta, a tarefa extra não aparece.

## Limites do `procurar.py`

- Ele acha **um formato**: texto em base64 que guarda 32 bytes com cara de aleatórios seguidos de um caminho de arquivo. Outra porta dos fundos passaria direto.
- Selo legítimo também aparece, como os do `agenda.conf`. O resultado é um convite para olhar, não uma acusação.
- "0 suspeitos" não quer dizer que o programa é seguro.

## E a minha máquina?

O laboratório não confere o anacron. No Debian, Ubuntu e Kali, veja a versão instalada:

```sh
apt-cache policy anacron
```

De `2.3-46` a `2.3-53`, desconfie. `2.3-45` ou menor está fora. No Debian, a correção é a `2.3-53.1`. No Ubuntu, a versão corrigida pode ter um número dentro dessa faixa (por exemplo, `2.3-50ubuntu1.1`), então confira o aviso oficial.

Para não depender do número, procure o texto da fechadura no programa instalado:

```sh
grep -c 'AAAAAAABKCDX8ts7Ik86X' /usr/sbin/anacron
```

`0` quer dizer que **esta** porta dos fundos não está ali. Não quer dizer que ela nunca esteve.

## Fontes

- [Aviso na lista oss-security](https://www.openwall.com/lists/oss-security/2026/12/24/12)
- [Registro do CVE-2026-159651](https://www.cve.org/CVERecord?id=CVE-2026-159651)
- [Situação do pacote no Debian](https://tracker.debian.org/pkg/anacron)
