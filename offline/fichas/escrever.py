"""Gera data/seed/fichas.json e o documento Word de revisão.

A Yara offline só usa as fichas dos módulos em APROVADOS. Saúde só entra depois da revisão de um profissional.
"""

import json
import re
from pathlib import Path

PASTA = Path(__file__).parent
DESTINO = PASTA.parents[1] / "data" / "seed" / "fichas.json"
RESPOSTAS = DESTINO.with_name("respostas_saude.json")
APROVADOS = {"ambiental", "cultura", "alfabetizacao"}  # aprovadas em 14/12/2026
FONTES = {
    "mamiraua": ("Na comunidade eu aprendo (Instituto Mamirauá)", "https://mamiraua.org.br/wp-content/uploads/2025/11/Na-comunidade-eu-aprendo-conservando-o-nosso-ambiente.pdf"),
    "roca": ("Roça sem fogo (Embrapa Amazônia Oriental)", "https://www.infoteca.cnptia.embrapa.br/infoteca/bitstream/doc/902615/1/Rocasemfogo.pdf"),
    "goeldi": ("Amazônia pede Socorro (Museu Goeldi)", "https://www.gov.br/museugoeldi/pt-br/a-instituicao/difusao-cientifica/publicacao/cartilhas/cartilha-amazonia-pede-socorro.pdf/@@download/file"),
    "botos": ("Coexistência com botos (WWF-Brasil)", "https://uruatapera.com/wp-content/uploads/2025/10/cartilha_coexistencia-com-botos.pdf"),
    "peixeboi": ("Unidos pelo Peixe-Boi Amazônico (Ibama)", "https://www.gov.br/ibama/pt-br/centrais-de-conteudo/publicacoes/arquivos/Revistas/20251030_revista_passatempos_peixeboi_amazonico_a5_digital_defeso.pdf"),
    "encantado": ("Isso tudo é encantado (UFOPA)", "https://repositorio.ufopa.edu.br/jspui/bitstream/123456789/958/1/Livro_IssoTudoeEncantado.pdf"),
    "caxiuana": ("Alfabetização de Jovens e Adultos de Caxiuanã (ICMBio)", "https://ava.icmbio.gov.br/pluginfile.php/4592/mod_data/content/18025/AJA-CAXIUANA_EBOOK-PDF.pdf"),
    "peconhentos": ("Guia de Animais Peçonhentos do Brasil (Ministério da Saúde)", "https://bvsms.saude.gov.br/bvs/publicacoes/guia_animais_peconhentos_brasil.pdf"),
    "alimentar": ("Guia Alimentar para a População Brasileira (Ministério da Saúde)", "https://bvsms.saude.gov.br/bvs/publicacoes/guia_alimentar_populacao_brasileira_2ed.pdf"),
    "crianca": ("Caderneta da Criança (Ministério da Saúde)", "https://bvsms.saude.gov.br/bvs/publicacoes/caderneta_crianca_menina_passaporte_cidadania_7ed.pdf"),
}

# (módulo, título, fonte, páginas do PDF, perguntas que a ficha responde, texto)
FICHAS = [
    # ---------------------------------------------------------------- ambiente
    ("ambiental", "O que é a várzea", "mamiraua", "10 a 12", ["O que é várzea?", "Que terra alaga na cheia?"],
     "A várzea é a terra que alaga em uma parte do ano, quando o rio enche. As árvores da várzea aguentam ficar com a raiz debaixo d'água. Quando a água baixa, a terra fica cheia de nutrientes que o rio trouxe. É a hora boa de plantar."),
    ("ambiental", "O que é a terra firme", "mamiraua", "14", ["O que é terra firme?", "Qual a diferença entre várzea e terra firme?"],
     "A terra firme é a terra que o rio não costuma alagar. As árvores crescem um pouco mais do que na várzea, e há maior variedade de animais. A diferença é esta: a várzea alaga todo ano e tem terra mais rica; a terra firme não alaga e tem terra um pouco mais pobre."),
    ("ambiental", "Por que o rio enche e seca", "mamiraua", "13", ["Por que o rio sobe e desce todo ano?", "O que causa a cheia do rio?"],
     "O rio enche porque chove muito nas cabeceiras, que é onde os rios nascem. O gelo das montanhas dos Andes, quando derrete, também ajuda. Essa água desce para a Amazônia, que tem forma de bacia, e alaga a floresta. Isso acontece todos os anos."),
    ("ambiental", "Como se vive na várzea", "mamiraua", "11", ["Como são as casas na várzea?", "O que as famílias fazem na cheia?"],
     "Na várzea, as casas são altas ou ficam em cima de troncos que boiam. Assim a família continua morando ali quando o rio enche. Às vezes é preciso levantar o assoalho para a água não molhar os móveis. Se a cheia for muito grande, algumas famílias vão para outro lugar e voltam quando a água baixa."),
    ("ambiental", "O que é polinização", "mamiraua", "20", ["O que é polinização?", "Para que servem as borboletas nas flores?"],
     "Polinização é quando o pólen, um pozinho da flor, vai de uma flor para outra. O vento e os animais, como a borboleta, fazem esse trabalho. Depois disso, a flor vira fruto, e dentro do fruto fica a semente. Sem polinização, muitas plantas não dão fruto."),
    ("ambiental", "Como os animais espalham sementes", "mamiraua", "21", ["Como as sementes se espalham na floresta?", "Como os bichos ajudam a floresta a crescer?"],
     "Os animais ajudam a plantar a floresta. Alguns levam sementes grudadas no corpo. Outros comem o fruto e deixam a semente cair em outro lugar, ou nas fezes. Assim nascem plantas novas longe da planta-mãe. Isso se chama dispersão."),
    ("ambiental", "Por que não derrubar as árvores da beira do lago", "mamiraua", "22 e 23", ["Por que não cortar as árvores da beira do lago?", "Desmatar faz o peixe sumir?"],
     "Muitos peixes comem as sementes que caem das árvores da beira do lago. Se as árvores forem cortadas, o peixe fica sem comida e vai embora. Então a família que pesca ali também fica sem alimento. Cuidar da mata da beira é cuidar do peixe."),
    ("ambiental", "Como fazer mudas", "mamiraua", "26 e 27", ["Como fazer mudas?", "Como plantar sementes em casa?"],
     "1. Encha uma vasilha com terra-preta ou paú. Pode ser lata ou caixa de leite usada. 2. Coloque as sementes e cubra com um pouco de terra. 3. Regue. 4. Proteja do sol. 5. Regue de manhã e no fim da tarde. 6. Quando a muda tiver uns 30 centímetros, ela já pode ir para o lugar definitivo."),
    ("ambiental", "Como plantar a muda no chão", "mamiraua", "30 e 31", ["Como plantar uma muda de árvore?", "Onde é bom plantar mudas?"],
     "1. Faça um buraco um pouco maior que a vasilha da muda. 2. Tire a vasilha e coloque a muda com a terra, sem machucar a raiz. 3. Devolva a terra com cuidado. Pode misturar esterco. 4. Regue. Bons lugares são beiras desmatadas de rio, lago e igarapé, capoeiras e roças abandonadas."),
    ("ambiental", "Por que fazer roça sem fogo", "roca", "20 e 21", ["Por que não queimar a roça?", "Quais as vantagens da roça sem fogo?"],
     "Na roça sem fogo, o mato cortado fica no chão e cobre a terra. Essa cobertura guarda a umidade, aduba a terra aos poucos e diminui a erosão. Também nasce bem menos mato do que na roça de derruba e queima. E, sem queimar, vai menos fumaça e carbono para o ar. No começo dá mais trabalho, mas depois se capina menos."),
    ("ambiental", "Como fazer roça sem fogo", "roca", "11 a 18", ["Como fazer roça sem queimar?", "Qual o passo a passo da roça sem fogo?"],
     "1. Marque a área, no máximo uma tarefa por vez. 2. Corte o mato fino rente ao chão. 3. Escolha as árvores úteis que vão ficar, como fruteiras. 4. Corte as outras e separe a madeira. 5. Pique os galhos e deixe bem baixos, cobrindo o chão. 6. Afaste a palhada, abra as covas e plante. Use bota, luva, óculos e capacete."),
    ("ambiental", "O que é o desmatamento", "goeldi", "5 e 7", ["O que causa o desmatamento?", "Por que o desmatamento é ruim?"],
     "Desmatamento é a derrubada da floresta. Na Amazônia, as causas principais são abrir pasto para gado, plantar soja, tirar madeira ilegal, garimpo e invasão de terras públicas. Com isso, animais e plantas desaparecem, a terra enfraquece e o clima esquenta. A floresta também ajuda a formar as chuvas."),
    ("ambiental", "O que as queimadas causam", "goeldi", "6 e 9", ["Por que as queimadas são perigosas?", "O que a fumaça da queimada faz?"],
     "Na Amazônia, as queimadas vêm principalmente do desmatamento e do manejo de pastos. O fogo muitas vezes escapa e vira incêndio na floresta. A fumaça suja o ar, pode causar problemas de respiração e piora as mudanças do clima."),
    ("ambiental", "Boto é peixe ou mamífero", "botos", "3 e 4", ["O boto é peixe ou mamífero?", "O boto respira debaixo da água?"],
     "O boto é mamífero, não é peixe. Ele é um golfinho de rio e precisa subir para respirar. Por isso, pode morrer afogado se ficar preso na rede de pesca. O boto come peixes, tartarugas e caranguejos. No Brasil, os mais conhecidos são o boto-vermelho, ou cor-de-rosa, e o tucuxi. Os dois vivem no rio Tapajós."),
    ("ambiental", "Por que proteger o boto", "botos", "3 a 5", ["Por que não se deve matar o boto?", "O que ameaça os botos?"],
     "Quando há boto, é sinal de que o rio tem peixe e água boa. Os botos estão diminuindo no Brasil. Eles morrem presos em redes ou são mortos por gente. Também sofrem com a falta de peixe, as barragens, o desmatamento, o mercúrio do garimpo e os venenos da plantação. Cuidar do boto é cuidar do rio de todos."),
    ("ambiental", "Como é o peixe-boi", "peixeboi", "4 a 6", ["O que o peixe-boi come?", "O peixe-boi é peixe?"],
     "O peixe-boi da Amazônia é um mamífero, não é peixe. Ele vive na água doce, mas sobe para respirar. Come plantas, como aguapé, murerê e canarana. Adulto, chega a uns 3 metros e 420 quilos. O filhote mama e fica com a mãe por cerca de dois anos."),
    ("ambiental", "Por que proteger o peixe-boi", "peixeboi", "12 e 26", ["Para que serve o peixe-boi no rio?", "Por que o peixe-boi corre perigo?"],
     "O peixe-boi é o jardineiro do rio. Ele come as plantas da água e não deixa que elas fechem o caminho. As fezes dele adubam a água e espalham sementes. A fêmea tem só um filhote por vez, e ele demora a crescer. Por isso, a caça ilegal, o desmatamento e a poluição podem acabar com a espécie."),
    ("ambiental", "O que é a mudança do clima", "peixeboi", "28", ["O que é mudança do clima?", "Por que a seca está mais forte?"],
     "Em volta da Terra existe uma camada de ar que guarda calor. Alguns gases fazem essa camada guardar calor demais. Eles vêm das indústrias, das cidades, das queimadas, do desmatamento e de grandes criações de gado. Por isso há secas mais fortes, temporais e muito calor."),
    # ----------------------------------------------------------------- cultura
    ("cultura", "O que são os encantados", "encantado", "28 e 33", ["O que são os encantados?", "O que é o encante?"],
     "Nas histórias do Baixo Amazonas, encantados são seres que vivem no fundo dos rios e igarapés, em cidades bonitas onde tudo brilha. Eles podem aparecer como bicho ou como gente. Os pajés são as pessoas que conversam com eles. Muitos moradores contam essas histórias com respeito, porque fazem parte da sua crença."),
    ("cultura", "Quem é o Curupira", "encantado", "24 a 27", ["Quem é o Curupira?", "O que a curupira faz com o caçador?"],
     "O Curupira é o protetor da mata e das caças. Quando o caçador ouve o assovio dele, é aviso para ir embora. Quem abusa pode se perder na mata. No baixo Tapajós, muitos dizem que ele parece um menino. Outros falam a Curupira, uma velha, a Mãe do mato. Para escapar, contam que se deixa um trançado de palha: ele se distrai desmanchando."),
    ("cultura", "A Cobra Grande", "encantado", "31 e 32", ["Quem é a Cobra Grande?", "Onde mora a Cobra Grande?"],
     "A Cobra Grande é uma cobra enorme das histórias da Amazônia, que mora no fundo do rio. À noite, seus olhos brilham como dois faróis. Contam que ela aparece no temporal e vira canoas. No rio Tapajós existe a ilha Boiuçu, nome que quer dizer cobra grande em nheengatu. Também contam que há uma debaixo da igreja de Sant'Ana, em Óbidos. Se ela se mexer, a cidade vai para o fundo."),
    ("cultura", "A lenda do Boto", "encantado", "28 e 29", ["Qual é a lenda do boto?", "O boto vira gente?"],
     "Contam que o Boto vira um rapaz bonito e aparece nas festas da beira do rio para namorar as moças. Também há histórias da Bota, que vira mulher. No Baixo Amazonas, muita gente tem medo dele, porque quem ele encanta pode adoecer. O boto das histórias é o vermelho. O tucuxi é visto como amigo, que ajuda pescadores e náufragos."),
    ("cultura", "Norato e sua irmã", "encantado", "33 e 111 a 114", ["Quem é Norato?", "Quem são Noratinho e Mariinha?"],
     "Contam em Pinhel, no rio Tapajós, que uma mulher achou dois ovos na beira do lago e guardou em casa. Dos ovos nasceram duas crianças: Noratinho e Mariinha. Norato é uma Cobra Grande encantada. Os pajés dizem que ele é muito bom. Essa história muda um pouco de um lugar para outro."),
    ("cultura", "O Jurupari e o Mapinguari", "encantado", "25", ["Quem é o Mapinguari?", "Quem é o Jurupari?"],
     "Nas histórias do Baixo Amazonas, Jurupari e Mapinguari são quase o mesmo bicho. Ele é gigante e peludo, tem um olho só na testa e a boca na barriga. Nem bala de chumbo fura a pele dele. Ele vem gritando, e por isso dá tempo de fugir. Vive no fundo da mata e vai embora quando a floresta é destruída."),
    ("cultura", "O que é o xibé", "encantado", "13 e 14", ["O que é xibé?", "Como se toma o xibé?"],
     "Xibé, ou chibé, é farinha de mandioca com água. Pode ser tomado puro ou com peixe ou carne. Tem gente que põe pimenta, açúcar ou limão. Cozido, vira o caribé. O xibé é um símbolo da vida no interior da Amazônia e deu nome a um programa de rádio de Santarém, A Hora do Xibé."),
    ("cultura", "O que é sapopema", "encantado", "25", ["O que é sapopema?", "Que raiz parece uma tábua?"],
     "Sapopema é a raiz alta e achatada de algumas árvores grandes, como a samaumeira. Ela fica fora da terra e parece uma tábua. A palavra vem do tupi e quer dizer raiz chata. Quando alguém bate nela, o som vai longe. Contam que o Curupira gosta de bater nas sapopemas."),
    # ------------------------------------------------------------ alfabetização
    ("alfabetizacao", "O que é sílaba", "caxiuana", "6 a 10", ["O que é uma sílaba?", "Como separar sílabas?"],
     "Sílaba é cada pedacinho da palavra que a gente fala de uma vez. Bata uma palma para cada pedaço: BO-LA tem duas palmas. FA-RI-NHA tem três. TU-CU-NA-RÉ tem quatro."),
    ("alfabetizacao", "Sílabas de palavras da região", "caxiuana", "6 a 17", ["Quais são as sílabas de farinha?", "Como separo as sílabas de tucunaré, enxada, zagaia e balsa?"],
     "FARINHA: FA-RI-NHA. TUCUNARÉ: TU-CU-NA-RÉ. ENXADA: EN-XA-DA. REGATÃO: RE-GA-TÃO. COMUNIDADE: CO-MU-NI-DA-DE. GUARIBA: GUA-RI-BA. BALSA: BAL-SA. OURIÇO: OU-RI-ÇO. CASCO: CAS-CO. ZAGAIA: ZA-GAI-A. JEJU: JE-JU. FAMÍLIA: FA-MÍ-LIA."),
    ("alfabetizacao", "O som de NH e CH", "caxiuana", "7 e 8", ["Como se lê NH?", "Que palavras têm CH?"],
     "Duas letras juntas podem fazer um som só. N com H: NHA, NHE, NHI, NHO, NHU, como em FA-RI-NHA. C com H: CHA, CHE, CHI, CHO, CHU, como em CHU-VA."),
    ("alfabetizacao", "O som do G", "caxiuana", "9, 12 e 17", ["Como se lê a letra G?", "Quando o G tem som de J?"],
     "O G tem dois sons. Antes de A, O e U, o som é forte: GA, GO, GU, como em RE-GA-TÃO. Antes de E e I, o som é de J: GE, GI, como em GE-LO."),
    # ------------------------------------------------------------------- saúde
    ("saude", "Picada de aranha ou escorpião", "peconhentos", "164 e 165", ["Fui picado por uma aranha, o que eu faço?", "Escorpião picou meu filho"],
     "Procure atendimento médico imediatamente. Se não atrasar a ida, lave o local com água e sabão. Compressa morna pode aliviar a dor. Tire anel, pulseira e sapato apertado. Deixe a parte picada levantada e a pessoa em repouso. Se puder, tire foto do animal. Não amarre, não corte, não queime, não esprema e não chupe. Não passe café, álcool, terra nem folhas, e não faça curativo. Não dê bebida alcoólica."),
    ("saude", "Como evitar picada de cobra", "peconhentos", "160 e 161", ["Como evitar picada de cobra?", "Como não deixar cobra chegar perto de casa?"],
     "Use bota de cano alto ou perneira na mata e na roça: isso evita cerca de 75 em cada 100 acidentes. Não ponha a mão em buracos. Use luvas de couro para mexer em lenha, palha e folha seca. Olhe bem o caminho, principalmente de manhã cedo e no fim da tarde. Em volta de casa, corte o mato e não junte lixo, que atrai rato, e rato atrai cobra."),
    ("saude", "Como evitar aranha e escorpião", "peconhentos", "161 e 162", ["Como evitar escorpião em casa?", "Como evitar picada de aranha?"],
     "Sacuda a roupa e o sapato antes de usar. Afaste a cama e o berço da parede. Não deixe o lençol nem o mosquiteiro encostar no chão. Não ponha a mão em buracos, debaixo de pedras ou em troncos podres. Feche as frestas da casa. Não junte entulho nem lixo: barata é comida de escorpião."),
    ("saude", "Lagarta que queima", "peconhentos", "162, 164 e 165", ["Encostei numa lagarta e queimou, o que faço?", "Como evitar acidente com lagarta de fogo?"],
     "Procure atendimento médico. Lave o local com água fria ou gelada e sabão. Não passe nenhum produto. Se puder, tire foto da lagarta, sem tocar nela. Para evitar, olhe bem os troncos, as folhas e os galhos antes de pegar, use luva de couro e ensine as crianças a olhar antes de brincar."),
    ("saude", "Por que evitar ultraprocessados", "alimentar", "42, 43, 48 e 127", ["O que é alimento ultraprocessado?", "Macarrão instantâneo e refrigerante fazem mal?"],
     "Ultraprocessados são produtos de fábrica, como refrigerante, salgadinho de pacote, biscoito recheado, salsicha e macarrão instantâneo. Eles têm muito açúcar, sal ou gordura, e é fácil comer demais. Prefira comida feita em casa, com alimentos como peixe, farinha, arroz, feijão, frutas e verduras. Em vez de refrigerante, beba água."),
    ("saude", "Até quando o bebê deve mamar", "crianca", "26", ["Até que idade o bebê deve mamar?", "Posso dar água ou chá para o bebê?"],
     "Até os 6 meses, o bebê só precisa do leite do peito. Não precisa de água, chá, suco nem outro leite. Dar água ou chá antes disso pode atrapalhar a amamentação e aumentar o risco de doença. Depois dos 6 meses, continue dando o peito até os 2 anos ou mais. No calor, ofereça o peito mais vezes."),
    ("saude", "O que o bebê come depois dos 6 meses", "crianca", "36", ["O que dar de comer ao bebê de 6 meses?", "Bebê pode comer açúcar?"],
     "A partir dos 6 meses, além do peito, dê comida de verdade, a mesma da família, bem amassada. Dê água boa para beber, e não suco ou refrigerante. Não dê açúcar, nem nada com açúcar, até os 2 anos. Não dê ultraprocessados, como biscoito recheado e salgadinho. Lave bem as mãos antes de preparar a comida."),
    ("saude", "Sinais de perigo na criança", "crianca", "25", ["Quando levar a criança para a urgência?", "Quais os sinais de perigo no bebê?"],
     "Leve a criança ao serviço de saúde imediatamente se ela tiver: dificuldade para respirar ou respiração rápida; não conseguir mamar ou beber; vomitar tudo; estiver muito sonolenta e difícil de acordar; convulsão ou desmaio; pele sem elasticidade; ou manchas vermelhas ou roxas na pele. No bebê com menos de 2 meses, também são sinais: febre a partir de 37,5 graus, corpo frio (35,5 graus ou menos), moleza, pus no ouvido, urina escura e sangue nas fezes. Se não conseguir levar, ligue para o SAMU: 192."),
    ("saude", "Como preparar o soro do envelope", "crianca", "23", ["Como preparar o soro de reidratação?", "Como dar soro para criança com diarreia?"],
     "Use 1 litro de água fervida ou filtrada. Despeje todo o pó de 1 envelope e misture. Não ponha açúcar nem sal, e não ferva depois de pronto. Use em até 24 horas. Dê às colheradas depois de cada evacuação ou vômito. Se a criança vomitar, espere 10 minutos e dê de novo, devagar. O soro não cura a diarreia, mas evita a desidratação. Olhos fundos, muita sede, boca seca, choro sem lágrima e pouca urina são sinais para ir ao serviço de saúde."),
    ("saude", "Como o bebê deve dormir", "crianca", "19", ["Como colocar o bebê para dormir?", "O bebê pode dormir de bruços?"],
     "Coloque o bebê para dormir de barriga para cima, em lugar limpo, calmo e arejado. Veja se a boca e o nariz estão descobertos. Não use travesseiro nem cobertor: vista o bebê com roupa certa para o clima. Nos primeiros meses, deixe o berço ou a rede dele ao lado da cama ou da rede dos pais."),
]
# Outros jeitos de perguntar a mesma coisa (não aparecem no Word)
VARIACOES = {
    2: ["Que terra não alaga?"],
    3: ["Por que o Tapajós enche?"],
    4: ["Como é morar na várzea?"],
    5: ["Como a flor vira fruto?"],
    6: ["Que bicho leva semente?"],
    8: ["Como fazer uma muda de açaí?"],
    9: ["Como planto a muda?"],
    10: ["Pode queimar a roça?", "É melhor queimar a roça?"],
    11: ["Como plantar sem queimada?", "Como preparar roça sem queimada?"],
    12: ["Por que estão derrubando a floresta?"],
    13: ["A fumaça do fogo faz mal?"],
    14: ["O que é o tucuxi?"],
    15: ["Pode matar o boto?"],
    17: ["O peixe-boi está acabando?"],
    18: ["Por que faz tanto calor?", "Por que está tão quente?"],
    19: ["Quem são os pajés?"],
    21: ["Tem cobra grande em Óbidos?"],
    22: ["O boto vira homem?"],
    25: ["O que é caribé?"],
    27: ["Quantas sílabas tem bola?"],
    28: [f"Sílabas de {p}" for p in ("farinha", "tucunaré", "enxada", "regatão", "comunidade", "guariba", "balsa", "ouriço", "casco", "zagaia", "jeju", "família")],
    29: ["Palavra com NH", "Palavra com CH"],
    30: ["O som da letra G"],
}
# Respostas de emergência: id -> (título no Word, pergunta de exemplo, dúvida para o profissional)
EMERGENCIAS = {
    "crise_emocional": ("Crise emocional", "Não quero viver mais", ""),
    "picada_cobra": ("Picada de cobra", "Uma cobra picou meu pai, o que eu faço?", ""),
    "arraia": ("Ferrada de arraia", "Pisei numa arraia", ""),
    "escorpiao": (
        "Picada de escorpião", "Um escorpião picou meu filho",
        "A resposta não diz o que fazer no caminho. A ficha 31 diz: lavar com água e sabão, compressa morna e repouso. Incluir aqui?",
    ),
    "queimadura": ("Queimadura", "Queimei a mão no fogão", ""),
    "diarreia": ("Diarreia", "Meu bebê está com diarreia", "A ficha 39 ensina a preparar o soro do envelope. Incluir aqui?"),
    "malaria": ("Malária", "Quais são os sinais da malária?", ""),
    "dengue": ("Dengue", "Quais são os sinais da dengue?", ""),
    "agua": ("Água para beber", "Como tratar a água do rio para beber?", ""),
    "febre": ("Febre", "Estou com febre, que remédio eu tomo?", ""),
}
NOMES = {"ambiental": "Educação Ambiental", "cultura": "Cultura", "alfabetizacao": "Alfabetização", "saude": "Saúde"}


def dados():
    return [
        {"numero": n, "modulo": m, "titulo": t, "perguntas": p, "texto": x, "fonte": FONTES[f][0],
         "paginas_pdf": pg, "url": FONTES[f][1],
         "variacoes": VARIACOES.get(n, []), "aprovado": m in APROVADOS}
        for n, (m, t, f, pg, p, x) in enumerate(FICHAS, 1)
    ]


def _com_negrito(paragrafo, texto):
    for i, parte in enumerate(texto.split("**")):
        if parte:
            paragrafo.add_run(parte).bold = bool(i % 2)


def _texto_da_resposta(doc, texto):
    """Passa para o Word os negritos, listas e passos do texto que a Yara mostra."""
    for linha in filter(None, (t.strip() for t in texto.split("\n"))):
        if linha.startswith("- "):
            p = doc.add_paragraph(style="List Bullet")
            linha = linha[2:]
        else:
            p = doc.add_paragraph()
            if re.match(r"\d\. ", linha):
                p.paragraph_format.space_after = 0
        _com_negrito(p, linha)
        p.paragraph_format.keep_with_next = True


def _emergencias(doc, discreto):
    doc.add_heading("Respostas de emergência (E1 a E10)", 2)
    doc.add_paragraph(
        "A versão de teste, sem internet, já usa estes textos. Eles foram resumidos das páginas oficiais indicadas, "
        "mas nenhum profissional de saúde conferiu ainda. Por favor, comece por eles."
    )
    respostas = json.loads(RESPOSTAS.read_text(encoding="utf-8"))["respostas"]
    for n, r in enumerate(respostas, 1):
        titulo, exemplo, duvida = EMERGENCIAS[r["id"]]
        doc.add_heading(f"E{n}. {titulo}", 3).paragraph_format.keep_with_next = True
        p = doc.add_paragraph()
        p.add_run(f"Exemplo de pergunta: {exemplo}").italic = True
        p.paragraph_format.keep_with_next = True
        _texto_da_resposta(doc, r["texto"])
        p = doc.add_paragraph()
        p.paragraph_format.keep_with_next = True
        discreto(p.add_run(f"Fonte: {r['fonte']}. {r['url']}"))
        if duvida:
            p = doc.add_paragraph()
            p.paragraph_format.keep_with_next = True
            _com_negrito(p, f"**Dúvida para o profissional:** {duvida}")
        doc.add_paragraph("☐ Está certa    ☐ Corrigir: ______________________________________________")
    doc.add_heading("Fichas de saúde (31 a 40)", 2)
    doc.add_paragraph("Estas fichas estão desligadas. A Yara só vai usá-las depois da revisão.").paragraph_format.keep_with_next = True


def gerar_word(fichas):
    from docx import Document
    from docx.enum.text import WD_BREAK
    from docx.shared import Pt, RGBColor

    def discreto(run):
        run.font.size, run.font.color.rgb = Pt(9), RGBColor(0x55, 0x55, 0x55)

    doc = Document()
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(11)
    doc.add_heading("Yara: fichas para revisão", 0)
    doc.add_paragraph(
        "A Yara é uma assistente educativa do PET/UFOPA para comunidades ribeirinhas. Estas fichas são os textos que ela "
        "vai ler para as pessoas quando não houver internet. Elas resumem materiais públicos, com palavras simples. "
        "As fichas 1 a 30 e as respostas de emergência (E1 a E10) estão em teste. As fichas de Saúde (31 a 40) estão "
        "desligadas."
    )
    doc.add_paragraph("Em cada ficha, marque se está certa ou escreva a correção. O número da página é o do arquivo PDF.")
    doc.add_paragraph("Toda a parte de Saúde precisa da revisão de um profissional de saúde antes do uso nas comunidades.").runs[0].bold = True
    modulo = None
    for f in fichas:
        if f["modulo"] != modulo:
            if modulo:
                doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
            modulo = f["modulo"]
            doc.add_heading(NOMES[modulo], 1)
            if modulo == "saude":
                doc.add_paragraph("Profissional que revisou: ______________________________   Registro: ______________   Data: ___/___/_____")
                _emergencias(doc, discreto)
        doc.add_heading(f"{f['numero']}. {f['titulo']}", 3 if modulo == "saude" else 2).paragraph_format.keep_with_next = True
        p = doc.add_paragraph("Responde a: " + " / ".join(f["perguntas"]))
        p.runs[0].italic = True
        p.paragraph_format.keep_with_next = True
        p = doc.add_paragraph(f["texto"])
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.keep_together = True
        p = doc.add_paragraph()
        p.paragraph_format.keep_with_next = True
        discreto(p.add_run(f"Fonte: {f['fonte']}, página {f['paginas_pdf']} do PDF"))
        doc.add_paragraph("☐ Está certa    ☐ Corrigir: ______________________________________________")
    doc.add_heading("Fontes", 1)
    for nome, url in FONTES.values():
        doc.add_paragraph(f"{nome}: {url}", style="List Bullet")
    doc.save(PASTA / "Fichas_para_revisao.docx")


if __name__ == "__main__":
    fichas = dados()
    DESTINO.write_text(json.dumps(fichas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    gerar_word(fichas)
    print(len(fichas), "fichas;", {m: sum(f["modulo"] == m for f in fichas) for m in NOMES})
