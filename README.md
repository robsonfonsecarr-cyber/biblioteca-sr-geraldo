# Biblioteca do Sr. Geraldo

Protótipo acadêmico para cadastrar e consultar os livros da biblioteca, desenvolvido no Projeto de Extensão I do curso de ADS.

## Funcionalidades

- Cadastrar livros com número do caderno e título.
- Registrar autor, classificação/CDD, localização e observações.
- Listar e pesquisar livros por número, título ou autor.
- Consultar detalhes e editar os registros.
- Impedir números de cadastro duplicados.
- Salvar os dados em um banco SQLite local.

## Tecnologias

- Python 3.10 ou superior.
- HTML e CSS.
- SQLite.

O programa utiliza apenas a biblioteca padrão do Python, sem precisar instalar pacotes adicionais.

## Como executar no Windows

1. Instale o Python.
2. Baixe o arquivo Biblioteca_Simples.py.
3. Dê dois cliques no arquivo.
4. O navegador abrirá o sistema automaticamente.

Também é possível executar pelo terminal, na pasta do arquivo:

`py Biblioteca_Simples.py`

Mantenha a janela preta do programa aberta durante o uso. Para encerrar, feche essa janela.

## Armazenamento e backup

Os cadastros ficam no arquivo acervo_biblioteca.db, criado automaticamente na mesma pasta do programa.

Fechar o sistema não apaga os registros.

Para fazer backup, feche o programa e copie o banco de dados para outro local. Se mudar o programa de pasta, leve também o banco para manter os cadastros.

## Situação do projeto

Foram realizados testes iniciais com dados fictícios: cadastro, pesquisa por número, edição, campos obrigatórios, duplicidade e persistência após reiniciar.

A avaliação com o Sr. Geraldo ainda está pendente.

Esta versão funciona localmente e não possui login nem controle de empréstimos.

## Apoio ao desenvolvimento

O desenvolvimento contou com apoio de inteligência artificial. A equipe é responsável pela revisão, compreensão e validação do código.
