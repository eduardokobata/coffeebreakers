Quero fazer mais uma rodada de ajustes no **Marco**, se for modificar algo da interface, faça-o aplicando as skills de front-end do repositório e mantendo a identidade visual (**Azul Cobalto**, **Laranja Vibrante**, **Chispas**, modo claro e escuro, e demais regras já estabelecidas).

### 1. Tira-Dúvidas com Chatbot de IA Após Errar no Quiz (Interface do Marco)
- Quando o aluno estiver respondendo a um **quiz pela interface do Marco** e **errar uma questão**, disponibilize a opção de **tirar uma dúvida com um chatbot de IA** diretamente ali no fluxo pós-erro.
- **Integração com a API existente:** inspecione o código do back-end/serviços de API já implementados no projeto para rotas de tutor/LLM/conteúdo/estudo e integre esse chatbot consumindo a API já existente (sem criar mock solto se já houver endpoint/serviço pronto; trate adequadamente estados de carregamento, erro/indisponibilidade e contexto da questão/habilidade quando suportado).
- Mantenha o tom acolhedor e claro para o Ensino Fundamental I e II, ajudando o aluno a entender o porquê do erro sem entregar a resposta pronta sem explicação.

### 2. Troca de Foto de Perfil / Skins (Sem Balão "Sem fotos próprias")
- Na interface de mudar a foto de perfil / skins do boneco do Marco, **remova o balão/aviso `"Sem fotos próprias"`.**
- Não deve ser permitido adicionar/enviar arquivos de foto próprios, mas isso já fica implícito pela própria seleção de skins do Marco — não precisa ficar explicitando nem exibindo balão com essa mensagem.

### 3. Crédito da "Coffeebreakers" no Rodapé
- No rodapé onde aparece `"© 2026 Marco"` (ou equivalente), inclua crédito para **"Coffeebreakers"** de forma limpa, discreta e natural (ex.: `© 2026 Marco · Desenvolvido por Coffeebreakers` ou formato equivalente que combine com o layout).

### Como responder
1. Mostre onde a integração do chatbot pós-erro no quiz foi conectada à API já implementada no projeto e como funciona a UX após errar.
2. Confirme a remoção do balão `"Sem fotos próprias"` na troca de foto e como ficou o crédito da **Coffeebreakers** junto a `"© 2026 Marco"`.
3. Liste os arquivos criados e alterados.