Zona de comfort con la probabilidad de eleccion para cada genero. Ranking por probabilidad de eleccion 
Distancia = dentro del ranking 
Recomendar entre 3 y 5. Dentro de cada distnacia escojo las de mejor valoracion
Umbral minimo de 40 de probabiliad de eleccion (un ou ms generos)

Val del usuario --> Comparar vectores de recomendaciones de dos usuarios.  En sistemas normales

Usar como dimension adicional. Podemos ver que peliculas en X estado emocional y da valoraciones positivas.
Si ademas de eleccion podemos conocer la val y el estado emocional en el que se encuentra podemos establecer una nueva estrategia.








---------------

Si una pelicula ya contiene géneros de la zona de confort se pone a d=0? Como se gestiona esto
--> Zona de confort no puede ser pertenece o no, grado de probabilidad, mirar porcentaje de pertenencia a la zona de confort. Elaborar distancias dentro de la zona de confort. 
Intensidad d la emocion define porcentaje a aceptar d la zona de confort
Grado de confort que quiero en funcion de polaridad y valencia de la emocion
Hacer un percentil basado en la distancia de un arosal 0

Version 2 ranking ms fino basado en considerar el arosal o la intensidad de laa emocion, percentil 

Completar experimento personal

Utilizar valoracion de recomendacion para sustituir nota global por ella cuando se obtenga


FEITO DESDE A ANTERIOR REUNION:
- en recomendar peliculas o ranking pasa de facerse segun conteo de generos a segun porcentaje sobre o total de peliculas
e esto axuda a definir a zona de confort como os generos mais vistos que supoñan ms dun 40% de visionado do usuario (antes eran 2 mais vistos)
- modificado recomendar_peliculas para ter un switch case en funcion d Version
-v1 pasa a recomendar solo si e positiva ou negativa se esta dentro ou fora de zona d confort (clasificacion binaria)
-v2, definense en emotion_service duas funcions (unha para calcular o arousal e outra para pasar a percentil)
    - calculo arousal usase uns pesos predeterminados por emocion, calcula a polaridad do texto usando o que nos devolve a ia e se normaliza
    - ese arousal pasase a un percentil, permitindo saber se a polaridad detectada é habitual no usuario ou non
    - ahora a maior arousal maior se busca sair da zona de confort se a emocion e positiva (definese unha funcion de forma que o arousal fai que pondere ms) e ao reves se e negativa

-v3, pasamos de ver a lista de confort como un array de generos, ahora para cada pelicula hai un indice de confort entre 0 e 1.
    - con percentil desde cero, aseguramos q nn se sempre se esta estresado nn se teña en conta
    - se e positiva ou negativa, en funcion do arousal buscase un target de indice de confort a buscar nas peliculas
    - calculase o score como a distancia entre o target e o indice de confort da pelicula