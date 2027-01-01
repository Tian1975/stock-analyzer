# Prova d'encert: regles fixades

Escrites i pujades **abans** de mirar cap resultat (1 de gener de 2027).
No es canvien després. Si mai cal canviar-les, es fa una prova nova amb un
altre nom i es conserva aquesta.

## Regles comunes

- Cada període: comprar 10 empreses a parts iguals i comparar-les amb la
  mitjana de totes les empreses disponibles aquell dia (Top 10 inclòs).
- Senyal amb dades fins al tancament d'un dia; compra al tancament de la
  sessió **següent**. Una sessió és un dia en què cotitza com a mínim la
  meitat de les empreses.
- Períodes que no se solapen: cada compra coincideix amb la venda anterior.
- Preus ajustats per dividends i splits, en la moneda de cada acció.
- Cost per comprar i vendre: **0,5%** (principal) i **1%** (prudent), restat
  sencer al Top 10 cada període. A la mitjana no se li resta res.
- Diferència = Top 10 - cost - mitjana. Interval amb la t de Student.

## Prova A: el model complet (`scripts/audit_top10.py`)

- Top 10 de mitjà termini, recalculat amb el motor 1.1.0 a partir de
  `data/history/raw/`. Només dades reals, des del 2026-07-14.
- **1 mes (21 sessions).** «Encerta» si hi ha 16 períodes o més i l'interval
  del 95%, amb cost del 0,5%, queda tot per sobre de zero. Altrament,
  «no demostrat».
- **3 mesos (63 sessions).** Sempre «NO CONCLOENT»: no hi ha prou períodes.

## Prova B: només senyals tècnics (`scripts/audit_tecnic.py`)

- **Senyal principal, l'únic que decideix:** la part tècnica del mitjà
  termini, amb els pesos del model: 4/7 Tendència + 3/7 Momentum. Mateixes
  fórmules que producció, amb 2 anys de preus previs.
- **Informatius, no decideixen res:** Momentum sol i Tendència sola.
- Horitzons: 1 mes (21 sessions) i 6 mesos (126).
- Empreses: les 110 d'avui. Cadascuna hi entra quan té 200 sessions en els
  2 anys previs. Es comença el primer dia amb 50 empreses.
- Neteja: es descarten els preus no positius i, si en un dia el preu es
  multiplica o divideix per més de 3, tot l'historial anterior de l'empresa.
- **Desenvolupament:** fins al 2021-12-31. **Reserva:** del 2022-01-01 al
  2026-12-30. La reserva es mira un sol cop, després del desenvolupament.
- Interval del **97,5%**, perquè es proven dos horitzons. Cost del 0,5%.
- Veredicte per horitzó:
  - **Encerta:** l'interval queda per sobre de zero en els dos trams.
  - **Indici:** per sobre de zero en desenvolupament, i mitjana positiva
    però interval que inclou el zero en la reserva.
  - **Va en contra:** l'interval de la reserva queda per sota de zero.
  - **No demostrat:** qualsevol altre cas.
- A 6 mesos el resultat depèn del mes d'inici. Es publica també la mitjana
  amb cadascun dels 6 inicis possibles, només com a informació.

## Biaix que no es pot corregir

**Les 110 empreses s'han triat avui**, sabent que han arribat a ser grans. Hi
falten les que van fer fallida, van ser comprades o es van encongir. Comprar
«el que puja» entre futures guanyadores és més fàcil que en la vida real:
la prova B pot sortir millor del que hauria estat, sobretot en els anys més
antics. Comparar amb la mitjana de les mateixes empreses ho redueix, però no
ho elimina. La reserva **tampoc no n'està lliure**.

Per tant, un bon resultat de la prova B no demostra que el model encerti. Un
de dolent sí que és un senyal d'alerta seriós.
