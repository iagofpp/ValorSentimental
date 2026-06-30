"""
Tests da proxección emocional ao modelo de Russell
(services/analisis_sentimientos.py).

Non cargan transformers: as funcións puras non o precisan e ``analizar_texto``
recibe un clasificador simulado (stub).
"""

import pytest

from services.analisis_sentimientos import (
    RUSSELL_COORDS,
    analizar_texto,
    calcular_valencia_continua,
    calculo_arousal,
    estimar_arousal_emocion_es,
    mapeo_emocion_valencia,
)


def test_coordenadas_de_russell():
    assert RUSSELL_COORDS == {
        "joy": (0.8, 0.5),
        "sadness": (-0.6, -0.5),
        "fear": (-0.6, 0.8),
        "anger": (-0.7, 0.7),
        "surprise": (0.0, 0.6),
        "disgust": (-0.5, 0.1),
        "others": (0.0, 0.0),
    }


class TestProyeccionRussell:
    def test_arousal_dunha_unica_emocion(self):
        # joy: arousal 0.5 en [-1,1] -> (0.5+1)/2 = 0.75
        assert calculo_arousal([{"label": "joy", "score": 1.0}]) == pytest.approx(0.75)
        # sadness: arousal -0.5 -> 0.25
        assert calculo_arousal([{"label": "sadness", "score": 1.0}]) == pytest.approx(0.25)

    def test_arousal_mestura_ponderada(self):
        # (0.5*0.5 + 0.5*(-0.5)) = 0 -> renormalizado 0.5
        mezcla = [{"label": "joy", "score": 0.5}, {"label": "sadness", "score": 0.5}]
        assert calculo_arousal(mezcla) == pytest.approx(0.5)

    def test_arousal_lista_baleira_e_neutro(self):
        assert calculo_arousal([]) == 0.5

    def test_valencia_continua_dunha_unica_emocion(self):
        # joy: valencia 0.8 -> (0.8+1)/2 = 0.9
        assert calcular_valencia_continua([{"label": "joy", "score": 1.0}]) == pytest.approx(0.9)

    def test_valencia_continua_lista_baleira_e_neutra(self):
        assert calcular_valencia_continua([]) == 0.5

    def test_estimar_arousal_por_emocion_es(self):
        assert estimar_arousal_emocion_es("alegria") == pytest.approx(0.75)
        assert estimar_arousal_emocion_es("tristeza") == pytest.approx(0.25)
        assert estimar_arousal_emocion_es("neutral") == pytest.approx(0.5)
        assert estimar_arousal_emocion_es("descoñecida") == pytest.approx(0.5)


def test_mapeo_emocion_valencia():
    assert mapeo_emocion_valencia("alegria") == "positivo"
    assert mapeo_emocion_valencia("sorpresa") == "positivo"
    assert mapeo_emocion_valencia("tristeza") == "negativo"
    # Ollo: aquí neutral conta como positivo (está en POSITIVE_EMOTIONS para a
    # clasificación binaria), ao contrario que normalizar_valencia_actual().
    assert mapeo_emocion_valencia("neutral") == "positivo"


class TestAnalizarTexto:
    def test_ordena_e_traduce_a_emocion_dominante(self):
        def clf_stub(_texto):
            # O pipeline de transformers devolve unha lista que envolve os resultados.
            return [[{"label": "joy", "score": 0.9}, {"label": "sadness", "score": 0.1}]]

        resultado, emocion_es, valencia = analizar_texto(clf_stub, "estou moi feliz")

        assert resultado[0]["label"] == "joy"   # ordenado por score desc
        assert emocion_es == "alegria"
        assert valencia == "positivo"

    def test_fallo_do_modelo_degrada_a_neutral(self):
        # Se o modelo falla, degradamos a "neutral" sen lanzar erro.
        def clf_que_falla(_texto):
            raise RuntimeError("modelo caído")

        resultado, emocion_es, valencia = analizar_texto(clf_que_falla, "texto calquera")

        assert emocion_es == "neutral"
        assert resultado == [{"label": "others", "score": 1.0}]
        assert valencia == "positivo"
