main:
(2d and 5 contour line 1d as depicted):
1. cascade csy4/pgu
(CascadeCsy4Pgu.recipe.json5)
2. cascade case/pgu
(CascadeCasEPgu.recipe.json5)
3. cascade pgu/case
(CascadePguCasE.recipe.json5)
----
si first cascade figure:
(2d and 5 contour line 1d as depicted):
FIRST:
4. cascade csy4/case
(CascadeCsy4CasE.recipe.json5)
5. cascade case/csy4
(CascadeCasECsy4.recipe.json5)
6. cascade pgu/csy4
(CascadePguCsy4.recipe.json5)
----
si all remainging cascade figures are just the original 6 with uORFs. they should be in order of appearance. e.g. the next si figure would be:
Cascade CasE/1wCsy4
(1wCsy4R_CasE.recipe.json5)
through
Cascade CasE/8xCsy4
(8xCsy4R_CasE.recipe.json5)
and so on (they all follow the same naming convention for respective erns)