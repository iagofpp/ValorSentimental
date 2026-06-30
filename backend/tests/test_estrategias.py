"""
Tests dos tres algoritmos de recomendacion e da fabrica de estratexias.

Usan a fixture ``muestreo_determinista`` para quitar o azar de
``sample_from_ranked`` e poder comprobar a orde exacta do ranking.
"""

import pytest

from modelos_servicios import ContextoEmocional, PerfilUsuario
from services.estrategias_recomendacion import (
    EstrategiaFactory,
    EstrategiaV1,
    EstrategiaV2,
    EstrategiaV3,
)


def ids(recomendacions):
    return [r["movie_id"] for r in recomendacions]


class TestEstrategiaV1:
    def test_emocion_positiva_recomenda_fora_da_zona_de_confort(self, muestreo_determinista, peli):
        perfil = PerfilUsuario(zona_confort={"Drama"}, tiene_historial=True)
        candidatas = [
            peli("A", "Comedy", rating_mean=4.5),
            peli("B", "Drama", rating_mean=5.0),   # dentro da zona -> debe excluírse
            peli("C", "Action", rating_mean=3.0),
        ]
        ctx = ContextoEmocional(emocion_es="alegria", arousal_actual=0.7, valencia_actual=0.8)

        res = EstrategiaV1().recomendar(candidatas, perfil, 3.0, limit=5, contexto=ctx, debug_context=None)

        assert "B" not in ids(res)
        # Fóra da zona, ordenado por calidade: A (4.5) antes que C (3.0).
        assert ids(res) == ["A", "C"]

    def test_emocion_negativa_recomenda_dentro_da_zona_de_confort(self, muestreo_determinista, peli):
        perfil = PerfilUsuario(zona_confort={"Drama"}, tiene_historial=True)
        candidatas = [peli("A", "Comedy"), peli("B", "Drama"), peli("C", "Action")]
        ctx = ContextoEmocional(emocion_es="tristeza", arousal_actual=0.4, valencia_actual=0.2)

        res = EstrategiaV1().recomendar(candidatas, perfil, 3.0, limit=5, contexto=ctx, debug_context=None)

        assert ids(res) == ["B"]

    def test_valoracion_persoal_reordena_por_xenero_preferido(self, muestreo_determinista, peli):
        # Adora o Drama (5/5) e detesta a Comedia (1/5). Aínda que a comedia teña
        # mellor nota global, a nota persoal debe priorizar o drama.
        perfil = PerfilUsuario(
            zona_confort={"Drama", "Comedy"},
            medias_rating_por_genero={"Drama": 5.0, "Comedy": 1.0},
            tiene_historial=True,
        )
        candidatas = [
            peli("CO", "Comedy", rating_mean=5.0),  # mellor nota global
            peli("DR", "Drama", rating_mean=3.0),   # peor nota global, xénero preferido
        ]
        ctx = ContextoEmocional(emocion_es="tristeza", arousal_actual=0.4, valencia_actual=0.2)

        res = EstrategiaV1().recomendar(candidatas, perfil, 3.0, limit=5, contexto=ctx, debug_context=None)

        assert ids(res) == ["DR", "CO"]

    def test_fallback_cando_a_zona_non_casa_con_ningunha_candidata(self, muestreo_determinista, peli):
        perfil = PerfilUsuario(zona_confort={"XeneroInexistente"}, tiene_historial=True)
        candidatas = [peli("A", "Comedy", rating_mean=5.0), peli("B", "Action", rating_mean=2.0)]
        ctx = ContextoEmocional(emocion_es="tristeza", arousal_actual=0.4, valencia_actual=0.2)

        res = EstrategiaV1().recomendar(candidatas, perfil, 3.0, limit=5, contexto=ctx, debug_context=None)

        # Sen interseccións, a base é o conxunto completo ordenado por calidade.
        assert ids(res) == ["A", "B"]


class TestEstrategiaV2:
    def test_emocion_negativa_prefire_mais_xeneros_da_zona(self, muestreo_determinista, peli):
        perfil = PerfilUsuario(zona_confort={"Drama", "Comedy"}, tiene_historial=True)
        candidatas = [
            peli("D1", "Drama|Comedy"),   # grao 2/2 = 1.0
            peli("D2", "Drama|Action"),   # grao 1/2 = 0.5
        ]
        ctx = ContextoEmocional(emocion_es="tristeza", arousal_actual=0.4, valencia_actual=0.2)

        res = EstrategiaV2().recomendar(candidatas, perfil, 3.0, limit=2, contexto=ctx, debug_context=None)

        assert ids(res) == ["D1", "D2"]

    def test_emocion_positiva_ordena_por_calidade_fora_da_zona(self, muestreo_determinista, peli):
        perfil = PerfilUsuario(zona_confort={"Drama"}, tiene_historial=True)
        candidatas = [
            peli("P1", "Sci-Fi", rating_mean=4.8),
            peli("P2", "Horror", rating_mean=2.5),
        ]
        ctx = ContextoEmocional(emocion_es="alegria", arousal_actual=0.7, valencia_actual=0.8)

        res = EstrategiaV2().recomendar(candidatas, perfil, 3.0, limit=2, contexto=ctx, debug_context=None)

        assert ids(res) == ["P1", "P2"]


class TestEstrategiaV3:
    def _ejecutar(self, ctx):
        perfil = PerfilUsuario(probabilidades_generos={"Drama": 0.6}, tiene_historial=True)
        candidatas = [
            {"movie_id": "A", "genres": "Drama", "rating_count": 100, "rating_mean": 4.0},
            {"movie_id": "B", "genres": "Comedy", "rating_count": 100, "rating_mean": 4.0},
        ]
        debug = {}
        EstrategiaV3().recomendar(candidatas, perfil, 3.0, limit=2, contexto=ctx, debug_context=debug)
        return debug

    def test_emocion_negativa_intensa_sube_o_confort_obxectivo(self, muestreo_determinista):
        # Cd = 0.5 + A*(0.5 - V);  V=0.2, A=1.0  ->  0.8
        ctx = ContextoEmocional(emocion_es="tristeza", arousal_actual=0.8,
                                valencia_actual=0.2, historico_arousal=[])
        debug = self._ejecutar(ctx)
        assert debug["arousal_percentil"] == 1.0
        assert debug["valencia_factor"] == pytest.approx(0.2)
        assert debug["target_confort"] == pytest.approx(0.8)

    def test_emocion_positiva_baixa_o_confort_obxectivo(self, muestreo_determinista):
        # V=0.9, A=1.0  ->  Cd = 0.5 + 1.0*(0.5 - 0.9) = 0.1
        ctx = ContextoEmocional(emocion_es="alegria", arousal_actual=0.8,
                                valencia_actual=0.9, historico_arousal=[])
        debug = self._ejecutar(ctx)
        assert debug["target_confort"] == pytest.approx(0.1)

    def test_zona_neutra_fixa_o_confort_a_0_5(self, muestreo_determinista):
        # 0.45 <= V <= 0.55  =>  target_confort = 0.5 (evita extremos ambiguos)
        ctx = ContextoEmocional(emocion_es="neutral", arousal_actual=0.5,
                                valencia_actual=0.5, historico_arousal=[])
        debug = self._ejecutar(ctx)
        assert debug["target_confort"] == 0.5


class TestEstrategiaFactory:
    def test_crea_a_estratexia_correcta(self):
        assert isinstance(EstrategiaFactory.crear("v1"), EstrategiaV1)
        assert isinstance(EstrategiaFactory.crear("v2"), EstrategiaV2)
        assert isinstance(EstrategiaFactory.crear("v3"), EstrategiaV3)

    def test_estratexia_descoñecida_lanza_value_error(self):
        with pytest.raises(ValueError):
            EstrategiaFactory.crear("v99")

    def test_rexistro_dinamico(self):
        class EstrategiaDummy(EstrategiaV1):
            pass

        EstrategiaFactory.registrar("dummy", EstrategiaDummy)
        try:
            assert isinstance(EstrategiaFactory.crear("dummy"), EstrategiaDummy)
            assert "dummy" in EstrategiaFactory.estrategias_disponibles()
        finally:
            EstrategiaFactory._registro.pop("dummy", None)
