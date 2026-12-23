"""Dados-padrão do QDAA, copiados da planilha QDAA (modelo): gêneros de subsistência, gêneros de QR
e a Quantidade Tabelar de QR. Tudo pode ser editado no sistema depois."""

# nome, per capita, unidade, regra do efetivo (C = café; AJ = (almoço+jantar)/2; CAJ = café/2 + (almoço+jantar)/4)
SUBSISTENCIA = [
 [
  "Açúcar",
  0.06,
  "kg",
  "CAJ"
 ],
 [
  "Arroz",
  0.1,
  "kg",
  "AJ"
 ],
 [
  "Café moído",
  0.02,
  "kg",
  "C"
 ],
 [
  "Paleta",
  0.48,
  "kg",
  "AJ"
 ],
 [
  "Lagarto",
  0.48,
  "kg",
  "AJ"
 ],
 [
  "Contra Filé",
  0.48,
  "kg",
  "AJ"
 ],
 [
  "Maminha",
  0.48,
  "kg",
  "AJ"
 ],
 [
  "Alcatra",
  0.48,
  "kg",
  "AJ"
 ],
 [
  "Patinho",
  0.48,
  "kg",
  "AJ"
 ],
 [
  "Coxão Duro",
  0.48,
  "kg",
  "AJ"
 ],
 [
  "Acém",
  0.48,
  "kg",
  "AJ"
 ],
 [
  "Coxão Mole",
  0.48,
  "kg",
  "AJ"
 ],
 [
  "Sobrecoxa / Coxa da asa",
  0.56,
  "kg",
  "AJ"
 ],
 [
  "Peito de Frango",
  0.48,
  "kg",
  "AJ"
 ],
 [
  "Filé de peito",
  0.48,
  "kg",
  "AJ"
 ],
 [
  "Macarrão espaguete",
  0.1,
  "kg",
  "AJ"
 ],
 [
  "Macarrão Penne",
  0.1,
  "kg",
  "AJ"
 ],
 [
  "Feijão Preto",
  0.12,
  "kg",
  "AJ"
 ],
 [
  "Feijão Cores",
  0.12,
  "kg",
  "AJ"
 ],
 [
  "Macarrão parafuso",
  0.1,
  "kg",
  "AJ"
 ],
 [
  "Leite em pó",
  0.08,
  "kg",
  "CAJ"
 ],
 [
  "Macarrão Talharim",
  0.1,
  "kg",
  "AJ"
 ],
 [
  "Margarina vegetal",
  0.02,
  "kg",
  "C"
 ],
 [
  "Óleo vegetal",
  0.025,
  "lt",
  "AJ"
 ],
 [
  "Carne suína (pernil / lombo)",
  0.56,
  "kg",
  "AJ"
 ],
 [
  "Bisteca suína",
  0.56,
  "kg",
  "AJ"
 ],
 [
  "Peixe pargo",
  0.56,
  "kg",
  "AJ"
 ],
 [
  "Filé de Tilápia",
  0.48,
  "kg",
  "AJ"
 ],
 [
  "Peixe guiaubo",
  0.48,
  "kg",
  "AJ"
 ]
]

# nome, per capita, unidade (o efetivo de QR é informado por linha, em cada dia)
QR_GENEROS = [
 [
  "POLPA DE FRUTA",
  0.04,
  "kg"
 ],
 [
  "ALFACE",
  0.219,
  "kg"
 ],
 [
  "APRESUNTADO",
  0.04,
  "kg"
 ],
 [
  "CEBOLA",
  0.46,
  "kg"
 ],
 [
  "CENOURA",
  0.278,
  "kg"
 ],
 [
  "FARINHA DE TRIGO",
  0.06,
  "kg"
 ],
 [
  "BATATA-DOCE",
  0.24,
  "kg"
 ],
 [
  "CREME DE LEITE",
  0.02,
  "kg"
 ],
 [
  "LEITE CONDENSADO",
  0.06,
  "kg"
 ],
 [
  "LINGUIÇA CALABRESA",
  0.05,
  "kg"
 ],
 [
  "OVOS DE GALINHA",
  0.2,
  "kg"
 ],
 [
  "PEPINO",
  0.04,
  "kg"
 ],
 [
  "REPOLHO",
  0.16,
  "kg"
 ],
 [
  "PIMENTÃO",
  0.06,
  "kg"
 ],
 [
  "SAL REFINADO",
  0.005,
  "kg"
 ],
 [
  "SALSICHA",
  0.2,
  "kg"
 ],
 [
  "LIMÃO",
  0.07,
  "kg"
 ],
 [
  "TOMATE (EXTRATO)",
  0.08,
  "kg"
 ],
 [
  "TOMATE IN NATURA",
  0.16,
  "kg"
 ],
 [
  "MORTADELA",
  0.579,
  "kg"
 ],
 [
  "QUEIJO MUSSARELA",
  0.219,
  "kg"
 ],
 [
  "REQUEIJÃO CREMOSO",
  0.4,
  "kg"
 ],
 [
  "MAIONESE",
  0.07,
  "kg"
 ],
 [
  "MAMÃO",
  0.25,
  "kg"
 ],
 [
  "MANDIOCA OU AIPIM",
  0.3,
  "lt"
 ],
 [
  "MELANCIA",
  0.3,
  "kg"
 ],
 [
  "MELÃO",
  0.3,
  "lt"
 ],
 [
  "GOIABA",
  0.1,
  "kg"
 ],
 [
  "FERMENTO QUÍMICO",
  0.0,
  "kg"
 ],
 [
  "FERMENTO BIOLÓGICO",
  0.0,
  "kg"
 ],
 [
  "FLOCOS DE MILHO",
  0.08,
  "kg"
 ],
 [
  "INHAME /CARÁ",
  0.2,
  "kg"
 ],
 [
  "BETERRABA",
  0.1,
  "kg"
 ]
]

# gênero, modo de preparo, sugestão de uso, per capita, fator de correção, quantidade tabelar calculada
QR_TABELAR = [
 [
  "ABACAXI",
  "CORTADO/PICADO",
  "SOBREMESA",
  "300g",
  "1,93",
  "579g"
 ],
 [
  "ABÓBORA",
  "COZIDA/REFOGADA",
  "GUARNIÇÃO (SOPA/QUIBEBE/PURÊ)",
  "300g",
  "1,33",
  "399g"
 ],
 [
  "ABÓBORA",
  "ENSOPADA",
  "ENTRADA (SALADA) OU GUARNIÇÃO",
  "240g",
  "1,33",
  "319g"
 ],
 [
  "ABOBRINHA",
  "COZIDA/REFOGADA",
  "ENTRADA (SALADA) OU GUARNIÇÃO",
  "250g",
  "1,26",
  "315g"
 ],
 [
  "ABOBRINHA",
  "ENSOPADA",
  "ENTRADA (SALADA) OU GUARNIÇÃO",
  "250g",
  "1,26",
  "315g"
 ],
 [
  "ACELGA",
  "CORTADA/PICADA",
  "ENTRADA (SALADA)",
  "150g",
  "1,42",
  "213g"
 ],
 [
  "ADOÇANTES DE MESA NATURAIS",
  "-",
  "CAFÉ DA MANHÃ/CEIA",
  "-",
  "-",
  "-"
 ],
 [
  "AGRIÃO",
  "CORTADO/PICADO",
  "ENTRADA (SALADA)",
  "100g",
  "1,78",
  "178g"
 ],
 [
  "ALCAPARRA EM CONSERVA",
  "-",
  "PREPARO DIVERSIFICADO",
  "20g",
  "1",
  "20g"
 ],
 [
  "ALFACE",
  "CORTADO/PICADO",
  "ENTRADA (SALADA)",
  "150g",
  "1,46",
  "219g"
 ],
 [
  "AMENDOIM",
  "-",
  "SOBREMESA",
  "10g",
  "1",
  "10g"
 ],
 [
  "APRESUNTADO/PRESUNTO",
  "-",
  "CAFÉ DA MANHÃ/CEIA",
  "40g",
  "1",
  "40g"
 ],
 [
  "ATUM EM CONSERVA",
  "-",
  "ENTRADA (SALADA)",
  "40g",
  "1",
  "40g"
 ],
 [
  "AZEITE DE DENDÊ",
  "-",
  "PREPARO DIVERSIFICADO",
  "10ml",
  "1",
  "10ml"
 ],
 [
  "AZEITE DE OLIVA",
  "-",
  "PREPARO DIVERSIFICADO",
  "10ml",
  "1",
  "10ml"
 ],
 [
  "AZEITONA EM CONSERVA",
  "-",
  "PREPARO DIVERSIFICADO",
  "10g",
  "1",
  "10g"
 ],
 [
  "BACON",
  "REFOGADO",
  "PREPARO DIVERSIFICADO",
  "20g",
  "1",
  "20g"
 ],
 [
  "BANANA",
  "CORTADO/PICADO",
  "SOBREMESA",
  "240g",
  "1,55",
  "372g"
 ],
 [
  "BATATA PROCESSADA (PALHA)",
  "-",
  "SALADA/GUARNIÇÃO OU CAFÉ DA MANHÃ/CEIA",
  "100g",
  "1",
  "100g"
 ],
 [
  "BATATA-DOCE",
  "COZIDA",
  "ENTRADA (SALADA) OU GUARNIÇÃO",
  "300g",
  "1,21",
  "363g"
 ],
 [
  "BATATA-DOCE",
  "COZIDA/ENSOPADA",
  "ENTRADA (MAIONESE) OU PRATO PRINCIPAL",
  "160g",
  "1,06",
  "170g"
 ],
 [
  "BATATA-INGLESA",
  "COZIDA",
  "GUARNIÇÃO (NHOQUE)",
  "240g",
  "1,06",
  "255g"
 ],
 [
  "BATATA-INGLESA",
  "COZIDA",
  "ENTRADA (SALADA MISTA)",
  "100g",
  "1,06",
  "106g"
 ],
 [
  "BATATA-INGLESA",
  "COZIDA",
  "GUARNIÇÃO (PURÊ/SAUTÉ)",
  "300g",
  "1,06",
  "318g"
 ],
 [
  "BEBIDA LÁCTEA",
  "-",
  "CAFÉ DA MANHÃ/CEIA",
  "400ml",
  "1",
  "400ml"
 ],
 [
  "BERINJELA",
  "COZIDA/REFOGADA",
  "ENTRADA (SALADA) OU GUARNIÇÃO",
  "280g",
  "1,08",
  "302g"
 ],
 [
  "BETERRABA",
  "COZIDA",
  "ENTRADA (SALADA COZIDA)",
  "240g",
  "1,53",
  "367g"
 ],
 [
  "BETERRABA",
  "RALADA",
  "ENTRADA (SALADA CRUA)",
  "100g",
  "1,53",
  "153g"
 ],
 [
  "BISCOITOS E BOLACHAS DOCES",
  "-",
  "CAFÉ DA MANHÃ/CEIA",
  "100g",
  "1",
  "100g"
 ],
 [
  "BISCOITOS E BOLACHAS SALGADAS",
  "-",
  "CAFÉ DA MANHÃ/CEIA",
  "100g",
  "1",
  "100g"
 ],
 [
  "BRÓCOLIS",
  "COZIDO",
  "GUARNIÇÃO",
  "100g",
  "1",
  "100g"
 ],
 [
  "BRÓCOLIS",
  "-",
  "RECHEIOS DE MASSA/TORTA",
  "120g",
  "2,56",
  "307g"
 ],
 [
  "CAFÉ SOLÚVEL",
  "-",
  "CAFÉ DA MANHÃ/CEIA",
  "20g",
  "1",
  "20g"
 ],
 [
  "CAJU",
  "CORTADO/PICADO",
  "SOBREMESA",
  "200g",
  "1",
  "200g"
 ],
 [
  "CALDOS (CARNE, GALINHA, PEIXE)",
  "-",
  "PREPARO DIVERSIFICADO",
  "-",
  "-",
  "-"
 ],
 [
  "CANJICA DE MILHO",
  "COZIDA",
  "SOBREMESA",
  "40g",
  "1",
  "40g"
 ],
 [
  "CAQUI",
  "CORTADO/PICADO",
  "SOBREMESA",
  "120g",
  "1,08",
  "130g"
 ],
 [
  "CARNE SALGADA P/ FEIJOADA (COSTELA)",
  "COZIDO",
  "PRATO PRINCIPAL",
  "130g",
  "1,28",
  "166g"
 ],
 [
  "CARNE SALGADA P/ FEIJOADA (MIX)",
  "COZIDO",
  "PRATO PRINCIPAL",
  "30g",
  "1",
  "30g"
 ],
 [
  "CARNE SALGADA P/ FEIJOADA (PÉ)",
  "COZIDO",
  "PRATO PRINCIPAL",
  "80g",
  "1",
  "80g"
 ],
 [
  "CARNE SALGADA P/ FEIJOADA (RABO)",
  "COZIDO",
  "PRATO PRINCIPAL",
  "30g",
  "1",
  "30g"
 ],
 [
  "CATCHUP",
  "-",
  "PREPARO DIVERSIFICADO",
  "30g",
  "1",
  "30g"
 ],
 [
  "CEBOLA",
  "-",
  "PREPARO DIVERSIFICADO",
  "30g",
  "1,53",
  "46g"
 ],
 [
  "CEBOLA",
  "REFOGADO",
  "PREPARO DIVERSIFICADO",
  "30g",
  "1,53",
  "46g"
 ],
 [
  "CEBOLA EM CONSERVA",
  "-",
  "ENTRADA (SALADA)",
  "60g",
  "1",
  "60g"
 ],
 [
  "CENOURA",
  "COZIDA/ENSOPADA",
  "GUARNIÇÃO OU PRATO PRINCIPAL",
  "160g",
  "1,16",
  "186g"
 ],
 [
  "CENOURA",
  "COZIDA",
  "ENTRADA (MAIONESE)",
  "50g",
  "1,16",
  "58g"
 ],
 [
  "CENOURA",
  "COZIDA",
  "ENTRADA (SALADA COZIDA)",
  "240g",
  "1,16",
  "278g"
 ],
 [
  "CENOURA",
  "RALADA",
  "ENTRADA (SALADA CRUA)",
  "-",
  "-",
  "-"
 ],
 [
  "CEREJA EM CALDA",
  "-",
  "SOBREMESA",
  "20g",
  "1",
  "20g"
 ],
 [
  "CHÁ PRONTO PARA CONSUMO",
  "-",
  "COMPLEMENTO",
  "400ml",
  "1",
  "400ml"
 ],
 [
  "CHICÓRIA OU ESCAROLA",
  "CORTADO/PICADO",
  "ENTRADA (SALADA)",
  "100g",
  "1,2",
  "120g"
 ],
 [
  "CHOCOLATE EM BARRA",
  "-",
  "SOBREMESA",
  "50g",
  "1",
  "50g"
 ],
 [
  "CHOCOLATE EM GOTAS",
  "-",
  "SOBREMESA",
  "20g",
  "1",
  "20g"
 ],
 [
  "CHOCOLATE GRANULADO",
  "-",
  "SOBREMESA",
  "20g",
  "1",
  "20g"
 ],
 [
  "CHUCHU",
  "COZIDO",
  "ENTRADA (SALADA)/GUARNIÇÃO",
  "80g",
  "1,35",
  "108g"
 ],
 [
  "CHUCHU",
  "COZIDO/ENSOPADO/REFOGADO",
  "PRATO PRINCIPAL COM CARNE",
  "240g",
  "1,35",
  "324g"
 ],
 [
  "COCO RALADO",
  "-",
  "SOBREMESA",
  "40g",
  "1",
  "40g"
 ],
 [
  "COGUMELO EM CONSERVA",
  "-",
  "ENTRADA (SALADA) OU PRATO PRINCIPAL",
  "20g",
  "1",
  "20g"
 ],
 [
  "CORAÇÃO DE FRANGO",
  "ASSADO",
  "PRATO PRINCIPAL",
  "150g",
  "1,2",
  "180g"
 ],
 [
  "COSTELA BOVINA",
  "COZIDA/ASSADA",
  "PRATO PRINCIPAL",
  "400g",
  "2",
  "800g"
 ],
 [
  "COUVE MANTEIGA",
  "PICADO/REFOGADO",
  "ENTRADA (SALADA) OU GUARNIÇÃO",
  "120g",
  "1,5",
  "180g"
 ],
 [
  "COUVE-FLOR",
  "COZIDO",
  "GUARNIÇÃO",
  "80g",
  "2,24",
  "179g"
 ],
 [
  "COUVE-FLOR",
  "COZIDO",
  "ENTRADA (SALADA)",
  "240g",
  "2,24",
  "538g"
 ],
 [
  "CREME DE LEITE",
  "-",
  "MOLHO",
  "10g",
  "1",
  "10g"
 ],
 [
  "CREME DE LEITE",
  "-",
  "SOBREMESA",
  "20g",
  "1",
  "20g"
 ],
 [
  "DOCE EM CALDA OU COMPOTA",
  "-",
  "SOBREMESA",
  "160g",
  "1",
  "160g"
 ],
 [
  "DOCE EM PASTA",
  "-",
  "SOBREMESA",
  "100g",
  "1",
  "100g"
 ],
 [
  "ERVILHA",
  "COZIDA",
  "ENTRADA (SALADA)",
  "200g",
  "1,04",
  "208g"
 ],
 [
  "ERVILHA EM CONSERVA",
  "-",
  "PREPARO DIVERSIFICADO",
  "20g",
  "1",
  "20g"
 ],
 [
  "ESPINAFRE",
  "CORTADO/PICADO",
  "ENTRADA (SALADA) OU GUARNIÇÃO",
  "100g",
  "1,79",
  "179g"
 ],
 [
  "ESPINAFRE",
  "REFOGADO",
  "ENTRADA (SALADA) OU GUARNIÇÃO",
  "100g",
  "1,79",
  "179g"
 ],
 [
  "FARINHA DE MILHO FLOCADA/BIJU",
  "-",
  "PREPARO DIVERSIFICADO",
  "50g",
  "1",
  "50g"
 ],
 [
  "FARINHA DE ROSCA",
  "EMPANAR",
  "PREPARO DIVERSIFICADO",
  "40g",
  "1",
  "40g"
 ],
 [
  "FARINHA DE TRIGO",
  "-",
  "MOLHO BRANCO",
  "20g",
  "1",
  "20g"
 ],
 [
  "FARINHA DE TRIGO",
  "EMPANAR",
  "PREPARO DIVERSIFICADO",
  "20g",
  "1",
  "20g"
 ],
 [
  "FARINHA DE TRIGO",
  "-",
  "CAFÉ DA MANHÃ/CEIA/TORTA/BOLO/PIZZA",
  "60g",
  "1",
  "60g"
 ],
 [
  "FEIJÃO CAUPI (FRADINHO OU VERDE)",
  "COZIDO",
  "ENTRADA (SALADA) OU GUARNIÇÃO (FAROFA)",
  "200g",
  "1,04",
  "208g"
 ],
 [
  "FERMENTO (BIOLÓGICO/QUÍMICO)",
  "-",
  "PREPARO DIVERSIFICADO",
  "-",
  "-",
  "-"
 ],
 [
  "FÍGADO BOVINO",
  "COZIDO/GRELHADO",
  "PRATO PRINCIPAL",
  "400g",
  "1,2",
  "480g"
 ],
 [
  "FLOCOS DE AVEIA",
  "-",
  "CAFÉ DA MANHÃ/CEIA",
  "50g",
  "1",
  "50g"
 ],
 [
  "FLOCOS DE MILHO",
  "-",
  "CAFÉ DA MANHÃ/CEIA",
  "80g",
  "1",
  "80g"
 ],
 [
  "FRANGO TEMPERADO",
  "MOLHO/ASSADO",
  "PRATO PRINCIPAL",
  "400g",
  "2",
  "800g"
 ],
 [
  "FRUTAS SECA/DESIDRATADA/LIOF.",
  "-",
  "GUARNIÇÃO OU PRATO PRINCIPAL",
  "40g",
  "1",
  "40g"
 ],
 [
  "GELEIA",
  "-",
  "CAFÉ DA MANHÃ/CEIA",
  "40g",
  "1",
  "40g"
 ],
 [
  "GLICOSE/GLUCOSE DE MILHO",
  "-",
  "SOBREMESA",
  "30g",
  "1",
  "30g"
 ],
 [
  "GOIABA",
  "-",
  "SOBREMESA",
  "100g",
  "1,22",
  "122g"
 ],
 [
  "GRANOLA",
  "-",
  "CAFÉ DA MANHÃ/CEIA",
  "40g",
  "1",
  "40g"
 ],
 [
  "GRÃO DE BICO",
  "COZIDO",
  "ENTRADA (SALADA)",
  "120g",
  "1",
  "120g"
 ],
 [
  "HAMBÚRGUER DE CARNE",
  "ASSADO/GRELHADO",
  "PRATO PRINCIPAL",
  "400g",
  "1",
  "400g"
 ],
 [
  "INHAME OU CARÁ",
  "COZIDO",
  "ENTRADA (SALADA) OU GUARNIÇÃO",
  "200g",
  "1,4",
  "280g"
 ],
 [
  "IOGURTE",
  "-",
  "CAFÉ DA MANHÃ/CEIA",
  "400ml",
  "1",
  "400ml"
 ],
 [
  "JILÓ",
  "COZIDO/REFOGADO",
  "ENTRADA (SALADA) OU GUARNIÇÃO",
  "160g",
  "1,08",
  "173g"
 ],
 [
  "LARANJA",
  "-",
  "SOBREMESA",
  "160g",
  "1,5",
  "240g"
 ],
 [
  "LEITE AROMATIZADO",
  "-",
  "CAFÉ DA MANHÃ/CEIA",
  "400ml",
  "1",
  "400ml"
 ],
 [
  "LEITE CONDENSADO",
  "-",
  "SOBREMESA",
  "60g",
  "1",
  "60g"
 ],
 [
  "LEITE DE COCO",
  "-",
  "SOBREMESA",
  "20ml",
  "1",
  "20ml"
 ],
 [
  "LEITE UHT",
  "-",
  "CAFÉ DA MANHÃ/CEIA",
  "400ml",
  "1",
  "400ml"
 ],
 [
  "LENTILHA",
  "COZIDA",
  "ENTRADA (SALADA)",
  "120g",
  "1",
  "120g"
 ],
 [
  "LIMÃO",
  "-",
  "MOLHO/TEMPERO",
  "50g",
  "1",
  "50g"
 ],
 [
  "LIMÃO",
  "-",
  "SOBREMESA",
  "70g",
  "1",
  "70g"
 ],
 [
  "LINGUIÇA CALABRESA/PAIO",
  "COZIDA/ASSADA",
  "PRATO PRINCIPAL",
  "50g",
  "1",
  "50g"
 ],
 [
  "LINGUIÇA PORTUGUESA/TOSCANA",
  "ASSADA",
  "GUARNIÇÃO OU PRATO PRINCIPAL",
  "200g",
  "1",
  "200g"
 ],
 [
  "MAÇÃ",
  "-",
  "SOBREMESA",
  "120g",
  "1,2",
  "144g"
 ],
 [
  "MAIONESE",
  "-",
  "SALADA",
  "70g",
  "1",
  "70g"
 ],
 [
  "MAMÃO",
  "CORTADO/PICADO",
  "SOBREMESA",
  "250g",
  "1,5",
  "375g"
 ],
 [
  "MANDIOCA OU AIPIM",
  "COZIDA",
  "GUARNIÇÃO",
  "300g",
  "1,31",
  "393g"
 ],
 [
  "MANDIOQUINHA/BATATA BAROA",
  "COZIDA",
  "ENTRADA (SALADA) OU GUARNIÇÃO",
  "200g",
  "1,15",
  "230g"
 ],
 [
  "MANGA",
  "CORTADA/PICADA",
  "SOBREMESA",
  "200g",
  "1,36",
  "272g"
 ],
 [
  "MANTEIGA DA TERRA/GARRAFA",
  "-",
  "PRATO PRINCIPAL",
  "20g",
  "1",
  "20g"
 ],
 [
  "MANTEIGA EXTRA",
  "-",
  "CAFÉ DA MANHÃ/CEIA",
  "20g",
  "1",
  "20g"
 ],
 [
  "MARACUJÁ",
  "-",
  "MOLHO",
  "100g",
  "3,8",
  "380g"
 ],
 [
  "MARACUJÁ",
  "-",
  "SOBREMESA",
  "200g",
  "3,8",
  "760g"
 ],
 [
  "MASSA FOLHADA",
  "-",
  "PARA ASSADOS",
  "150g",
  "1",
  "150g"
 ],
 [
  "MASSA PARA LASANHA/CANELONE",
  "-",
  "GUARNIÇÃO",
  "150g",
  "1",
  "150g"
 ],
 [
  "MAXIXE",
  "CORTADO/PICADO/COZIDO",
  "ENTRADA (SALADA) OU GUARNIÇÃO",
  "160g",
  "1,05",
  "168g"
 ],
 [
  "MELANCIA",
  "CORTADA/PICADA",
  "SOBREMESA",
  "300g",
  "1,9",
  "570g"
 ],
 [
  "MELÃO",
  "CORTADO/PICADO",
  "SOBREMESA",
  "300g",
  "1,37",
  "411g"
 ],
 [
  "MILHO VERDE",
  "COZIDO",
  "GUARNIÇÃO",
  "160g",
  "2,43",
  "389g"
 ],
 [
  "MILHO VERDE EM CONSERVA",
  "-",
  "PREPARO DIVERSIFICADO",
  "20g",
  "-",
  "20g"
 ],
 [
  "MISTURA EM PÓ BOLO E PÃES",
  "-",
  "CAFÉ DA MANHÃ/CEIA",
  "80g",
  "1",
  "80g"
 ],
 [
  "MOELA",
  "COZIDA",
  "PRATO PRINCIPAL",
  "400g",
  "1,2",
  "480g"
 ],
 [
  "MOLHO DE SHOYU",
  "-",
  "PREPARO DIVERSIFICADO",
  "4ml",
  "1",
  "4ml"
 ],
 [
  "MOLHO INGLÊS",
  "-",
  "PREPARO DIVERSIFICADO",
  "4ml",
  "-",
  "4ml"
 ],
 [
  "MOSTARDA",
  "-",
  "PREPARO DIVERSIFICADO",
  "40g",
  "1",
  "40g"
 ],
 [
  "PEPINO",
  "CORTADO/PICADO",
  "ENTRADA (SALADA)",
  "40g",
  "1",
  "40g"
 ],
 [
  "PICLES",
  "CORTADO/PICADO",
  "PREPARO DIVERSIFICADO",
  "400g",
  "2",
  "800g"
 ],
 [
  "MOLHO PICANTE",
  "-",
  "PREPARO DIVERSIFICADO",
  "4ml",
  "1",
  "4ml"
 ],
 [
  "MORANGA",
  "COZIDA/REFOGADA/ENSOPADA",
  "ENTRADA (SALADA)/GUARNIÇÃO (QUIBEBE/PURÊ)",
  "300g",
  "1,33",
  "399g"
 ],
 [
  "MORANGO",
  "CORTADO/PICADO",
  "SOBREMESA",
  "240g",
  "1,12",
  "319g"
 ],
 [
  "MORTADELA",
  "-",
  "CAFÉ DA MANHÃ/CEIA",
  "200g",
  "-",
  "224g"
 ],
 [
  "OVOS DE CODORNA",
  "COZIDO",
  "PREPARO DIVERSIFICADO",
  "30g",
  "1",
  "30g"
 ],
 [
  "OVOS DE GALINHA",
  "MEXIDOS/FRITO/COZIDO",
  "ENTRADA (SALADA)",
  "60g",
  "1",
  "60g"
 ],
 [
  "OVOS DE GALINHA",
  "OMELETE",
  "PREPARO DIVERSIFICADO",
  "200g",
  "1,13",
  "226g"
 ],
 [
  "OVOS DE GALINHA",
  "PUDIM, PANQUECA, BOLO, TORTA",
  "CAFÉ DA MANHÃ/CEIA OU PRATO PRINCIPAL",
  "400g",
  "1,13",
  "452g"
 ],
 [
  "PALMITO PUPUNHA EM CONSERVA",
  "-",
  "ENTRADA (SALADA)",
  "40g",
  "1",
  "45g"
 ],
 [
  "PÃO CARECA DOCE",
  "-",
  "CAFÉ DA MANHÃ/CEIA",
  "60g",
  "1",
  "60g"
 ],
 [
  "PÃO DE CACHORRO QUENTE",
  "-",
  "CAFÉ DA MANHÃ/CEIA",
  "100g",
  "1",
  "100g"
 ],
 [
  "PÃO DE FORMA",
  "-",
  "CAFÉ DA MANHÃ/CEIA",
  "100g",
  "1",
  "100g"
 ],
 [
  "PÃO DE HAMBÚRGUER",
  "-",
  "CAFÉ DA MANHÃ/CEIA",
  "100g",
  "-",
  "100g"
 ],
 [
  "PÃO DE QUEIJO",
  "-",
  "CAFÉ DA MANHÃ/CEIA",
  "120g",
  "1",
  "120g"
 ],
 [
  "PÃO FRANCÊS OU DE SAL",
  "-",
  "CAFÉ DA MANHÃ/CEIA",
  "150g",
  "1",
  "150g"
 ],
 [
  "PEITO DE PERU",
  "-",
  "CAFÉ DA MANHÃ/CEIA",
  "100g",
  "1",
  "100g"
 ],
 [
  "PEPINO EM CONSERVA",
  "-",
  "ENTRADA (SALADA)",
  "140g",
  "1,17",
  "164g"
 ],
 [
  "PERU TEMPERADO",
  "ASSADO",
  "PRATO PRINCIPAL",
  "60g",
  "1",
  "60g"
 ],
 [
  "PIMENTÃO",
  "CORTADO/PICADO",
  "ENTRADA (SALADA)",
  "60g",
  "1",
  "60g"
 ],
 [
  "POLPA DE FRUTA",
  "-",
  "PREPARO DIVERSIFICADO",
  "40g",
  "1,57",
  "63g"
 ],
 [
  "POLVILHO",
  "-",
  "COMPLEMENTO",
  "200g",
  "1",
  "200g"
 ],
 [
  "QUEIJO-MUSSARELA/PRATO/MINAS",
  "-",
  "PREPARO DIVERSIFICADO",
  "150g",
  "1",
  "150g"
 ],
 [
  "QUEIJO-MUSSARELA/PRATO/MINAS",
  "-",
  "PRATOS QUENTES",
  "40g",
  "1",
  "40g"
 ],
 [
  "QUEIJO COALHO",
  "-",
  "PREPARO DIVERSIFICADO",
  "50g",
  "1",
  "50g"
 ],
 [
  "QUEIJO RALADO",
  "-",
  "GUARNIÇÃO",
  "20g",
  "1",
  "20g"
 ],
 [
  "QUEIJO RICOTA FRESCA",
  "-",
  "ENTRADA (SALADA) OU SOBREMESA",
  "40g",
  "1",
  "40g"
 ],
 [
  "QUIABO",
  "COZIDO/REFOGADO",
  "ENTRADA (SALADA) OU GUARNIÇÃO",
  "180g",
  "1,31",
  "236g"
 ],
 [
  "QUIRERA DE MILHO",
  "-",
  "PREPARO DIVERSIFICADO",
  "80g",
  "1",
  "80g"
 ],
 [
  "REFRIGERANTE",
  "-",
  "COMPLEMENTO",
  "400ml",
  "1",
  "400ml"
 ],
 [
  "REPOLHO",
  "CORTADO/PICADO/COZIDO",
  "ENTRADA (SALADA) OU GUARNIÇÃO",
  "160g",
  "1,35",
  "216g"
 ],
 [
  "REQUEIJÃO CREMOSO",
  "-",
  "CAFÉ DA MANHÃ/CEIA",
  "40g",
  "-",
  "-"
 ],
 [
  "RÚCULA",
  "CORTADA/PICADA",
  "ENTRADA (SALADA)",
  "50g",
  "1",
  "50g"
 ],
 [
  "SAGU",
  "-",
  "SOBREMESA",
  "100g",
  "1,57",
  "157g"
 ],
 [
  "SAL IODADO (GROSSO/REFINADO)",
  "-",
  "PREPARO DIVERSIFICADO",
  "5g",
  "1",
  "5g"
 ],
 [
  "SALAME",
  "-",
  "CAFÉ DA MANHÃ/CEIA",
  "40g",
  "1",
  "40g"
 ],
 [
  "SALSICHA",
  "-",
  "CAFÉ DA MANHÃ/CEIA",
  "200g",
  "1",
  "200g"
 ],
 [
  "SARDINHA EM CONSERVA",
  "-",
  "GUARNIÇÃO (RECHEIOS)",
  "120g",
  "1",
  "120g"
 ],
 [
  "SELETA DE LEGUMES EM CONSERVA",
  "-",
  "ENTRADA/GUARNIÇÃO/TORTA/SUFLÊ",
  "60g",
  "1",
  "60g"
 ],
 [
  "SOBREMESA EM PÓ CHANTILLY",
  "-",
  "SOBREMESA",
  "40g",
  "1",
  "40g"
 ],
 [
  "SOBREMESA EM PÓ FLAN/MINGAU",
  "-",
  "SOBREMESA",
  "40g",
  "1",
  "40g"
 ],
 [
  "SOBREMESA EM PÓ GELATINA",
  "-",
  "SOBREMESA",
  "40g",
  "1",
  "40g"
 ],
 [
  "SOBREMESA EM PÓ PUDIM",
  "-",
  "SOBREMESA",
  "40g",
  "1",
  "40g"
 ],
 [
  "SORVETE",
  "-",
  "SOBREMESA",
  "40g",
  "1",
  "40g"
 ],
 [
  "TANGERINA",
  "-",
  "SOBREMESA",
  "120g",
  "1",
  "120g"
 ],
 [
  "TAPIOCA",
  "-",
  "PREPARO DIVERSIFICADO",
  "200g",
  "1,36",
  "272g"
 ],
 [
  "TOMATE (EXTRATO)",
  "-",
  "PREPARO DIVERSIFICADO",
  "80g",
  "1",
  "80g"
 ],
 [
  "TOMATE (MOLHO)",
  "-",
  "PREPARO DIVERSIFICADO",
  "80g",
  "1",
  "80g"
 ],
 [
  "TOMATE (POLPA)",
  "-",
  "PREPARO DIVERSIFICADO",
  "120g",
  "1",
  "120g"
 ],
 [
  "TOMATE IN NATURA",
  "COZIDO",
  "MOLHO",
  "200g",
  "1,61",
  "322g"
 ],
 [
  "TOMATE IN NATURA",
  "CORTADO/PICADO",
  "ENTRADA (SALADA)",
  "160g",
  "1,61",
  "257g"
 ],
 [
  "TOMATE IN NATURA",
  "CORTADO/PICADO",
  "ENTRADA (SALADA MISTA)",
  "70g",
  "1,61",
  "113g"
 ],
 [
  "TOMATE IN NATURA",
  "CORTADO/PICADO",
  "ENTRADA (VINAGRETE)",
  "20g",
  "1,61",
  "32g"
 ],
 [
  "TOMATE SECO EM CONSERVA",
  "-",
  "ENTRADA (SALADA)",
  "20g",
  "1",
  "20g"
 ],
 [
  "TORRADA",
  "-",
  "CAFÉ DA MANHÃ/CEIA",
  "100g",
  "1",
  "100g"
 ],
 [
  "TRIGO PARA QUIBE",
  "-",
  "GUARNIÇÃO (QUIBE ASSADO)",
  "100g",
  "1",
  "100g"
 ],
 [
  "TRIGO PARA QUIBE",
  "-",
  "ENTRADA (TABULE)",
  "40g",
  "1",
  "40g"
 ],
 [
  "UVA",
  "-",
  "SOBREMESA",
  "200g",
  "1,22",
  "244g"
 ],
 [
  "VAGEM",
  "COZIDA",
  "ENTRADA (SALADA)",
  "200g",
  "1,26",
  "252g"
 ],
 [
  "VAGEM",
  "REFOGADA",
  "GUARNIÇÃO",
  "160g",
  "1,26",
  "202g"
 ],
 [
  "VINAGRE DE VINHO",
  "-",
  "PREPARO DIVERSIFICADO",
  "20ml",
  "1",
  "20ml"
 ]
]
