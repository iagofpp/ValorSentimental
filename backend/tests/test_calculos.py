"""
Tests dos cálculos de recomendación (services/calculos.py): calidade con
suavizado bayesiano, grao de confort (discreto e ponderado por IDF), percentil
de arousal, normalización de valencia e construción do perfil de usuario.
"""

import math

import pytest

from config import GLOBAL_PRIOR_COUNT
from modelos_servicios import PerfilUsuario
from services.calculos import (
    calcular_idf_generos,
    calcular_pertenencia_zona_confort,
    construir_perfil_usuario,
    grado_confort_vector,
    normalizar_valencia_actual,
    obtener_generos_pelicula,
    percentil_desde_cero,
    puntuacion_calidad_global,
    puntuacion_calidad_personalizada,
    valencia_a_factor,
)


class TestPuntuacionCalidadGlobal:
    def test_constante_de_suavizado_e_50(self):
        assert GLOBAL_PRIOR_COUNT == 50.0

    def test_sen_valoracions_usa_a_media_global(self):
        row = {"rating_count": 0, "rating_mean": 0}
        assert puntuacion_calidad_global(row, media_global_ratings=3.0) == pytest.approx(3.0 / 5.0)

    def test_formula_bayesiana(self):
        # (n*media + C*global) / (n + C) / 5  con n=100, media=5, global=3, C=50
        row = {"rating_count": 100, "rating_mean": 5.0}
        esperado = ((100 * 5.0) + (50 * 3.0)) / (100 + 50) / 5.0
        assert puntuacion_calidad_global(row, media_global_ratings=3.0) == pytest.approx(esperado)
        assert esperado == pytest.approx(0.8666, abs=1e-3)

    def test_pelicula_con_poucas_valoracions_tira_cara_a_media_global(self):
        global_media = 3.0
        muitas = puntuacion_calidad_global({"rating_count": 1000, "rating_mean": 5.0}, global_media)
        poucas = puntuacion_calidad_global({"rating_count": 1, "rating_mean": 5.0}, global_media)
        # Con poucas valoracións o score regresa cara á media global.
        assert poucas < muitas

    def test_resultado_acotado_en_0_1(self):
        alto = puntuacion_calidad_global({"rating_count": 100, "rating_mean": 9999}, 3.0)
        assert 0.0 <= alto <= 1.0
        assert alto == 1.0


class TestPuntuacionCalidadPersonalizada:
    def test_sen_valoracions_persoais_iguala_a_global(self):
        perfil = PerfilUsuario(medias_rating_por_genero={})
        row = {"genres": "Drama", "rating_count": 100, "rating_mean": 4.0}
        assert puntuacion_calidad_personalizada(row, 3.0, perfil) == pytest.approx(
            puntuacion_calidad_global(row, 3.0)
        )

    def test_substitucion_total_cando_avaliou_todos_os_xeneros(self):
        # Drama de media 5/5 -> calidade persoal 1.0, ignorando a nota global (1.0).
        perfil = PerfilUsuario(medias_rating_por_genero={"Drama": 5.0})
        row = {"genres": "Drama", "rating_count": 100, "rating_mean": 1.0}
        assert puntuacion_calidad_personalizada(row, 1.0, perfil) == pytest.approx(1.0)

    def test_substitucion_parcial_mestura_persoal_e_global(self):
        # Drama avaliado (5/5 -> 1.0); Western sen avaliar -> calidade global.
        perfil = PerfilUsuario(medias_rating_por_genero={"Drama": 5.0})
        row = {"genres": "Drama|Western", "rating_count": 100, "rating_mean": 5.0}
        global_q = puntuacion_calidad_global(row, 3.0)
        esperado = (1.0 + global_q) / 2
        assert puntuacion_calidad_personalizada(row, 3.0, perfil) == pytest.approx(esperado)

    def test_nota_persoal_baixa_penaliza_o_xenero(self):
        # Detesta a comedia (1/5 -> 0.2) aínda que sexa boa globalmente.
        perfil = PerfilUsuario(medias_rating_por_genero={"Comedy": 1.0})
        row = {"genres": "Comedy", "rating_count": 100, "rating_mean": 5.0}
        assert puntuacion_calidad_personalizada(row, 3.0, perfil) == pytest.approx(0.2)


class TestGradoConfort:
    def test_obtener_generos_parsea_separador_barra(self):
        assert obtener_generos_pelicula({"genres": "Drama|Comedy|Action"}) == {"Drama", "Comedy", "Action"}

    def test_grado_confort_vector_interseccion_partida_total(self):
        # |Gp ∩ Zc| / |Gp|
        assert grado_confort_vector({"genres": "Drama|Comedy"}, {"Drama"}) == pytest.approx(0.5)
        assert grado_confort_vector({"genres": "Drama"}, {"Drama"}) == pytest.approx(1.0)
        assert grado_confort_vector({"genres": "Action"}, {"Drama"}) == pytest.approx(0.0)

    def test_grado_confort_vector_sen_xeneros_e_cero(self):
        assert grado_confort_vector({"genres": ""}, {"Drama"}) == 0.0
        assert grado_confort_vector({"genres": "Drama"}, set()) == 0.0

    def test_pertenencia_ponderada_media_dos_pesos(self):
        probs = {"Drama": 0.6, "Comedy": 0.2}
        assert calcular_pertenencia_zona_confort({"genres": "Drama|Comedy"}, probs) == pytest.approx(0.4)

    def test_pertenencia_ponderada_xenero_ausente_peso_cero(self):
        probs = {"Drama": 0.6}
        # (0.6 + 0) / 2
        assert calcular_pertenencia_zona_confort({"genres": "Drama|Western"}, probs) == pytest.approx(0.3)


class TestIDF:
    def test_idf_log_n_entre_df(self):
        movies = [
            {"genres": "Drama"},
            {"genres": "Drama"},
            {"genres": "Comedy"},
            {"genres": "Western"},
        ]
        idf = calcular_idf_generos(movies)
        assert idf["Drama"] == pytest.approx(math.log(4 / 2))
        assert idf["Western"] == pytest.approx(math.log(4 / 1))
        # Os xéneros raros pesan máis que os omnipresentes.
        assert idf["Western"] > idf["Drama"]

    def test_dataset_baleiro(self):
        assert calcular_idf_generos([]) == {}


class TestPercentilArousal:
    def test_fraccion_de_sesions_inferiores(self):
        # valores = [0.2,0.4,0.6,0.8] + [0.0] -> 3 de 5 son < 0.5
        assert percentil_desde_cero(0.5, [0.2, 0.4, 0.6, 0.8]) == pytest.approx(0.6)

    def test_arousal_maximo_devolve_1(self):
        assert percentil_desde_cero(0.9, [0.2, 0.4]) == 1.0

    def test_arousal_nulo_ou_negativo_devolve_0(self):
        assert percentil_desde_cero(0.0, [0.2, 0.4]) == 0.0
        assert percentil_desde_cero(-0.3, [0.2, 0.4]) == 0.0

    def test_usuario_novo_sen_historico_usa_cero_como_base(self):
        # Sen histórico, calquera arousal positivo queda por riba da base (0.0) -> 1.0
        assert percentil_desde_cero(0.3, []) == 1.0


class TestValencia:
    def test_valencia_a_factor_numerica_acotada(self):
        assert valencia_a_factor(0.2) == pytest.approx(0.2)
        assert valencia_a_factor(1.5) == 1.0
        assert valencia_a_factor(-0.5) == 0.0

    def test_valencia_a_factor_textual(self):
        assert valencia_a_factor("positivo") == 1.0
        assert valencia_a_factor("negativo") == 0.0
        assert valencia_a_factor("neutro") == 0.5
        assert valencia_a_factor(None) == 0.5

    def test_normalizar_valencia_numerica(self):
        assert normalizar_valencia_actual(0.7, "x") == "positivo"
        assert normalizar_valencia_actual(0.3, "x") == "negativo"
        assert normalizar_valencia_actual(0.5, "x") == "neutro"

    def test_normalizar_valencia_deriva_da_emocion(self):
        assert normalizar_valencia_actual(None, "alegria") == "positivo"
        assert normalizar_valencia_actual(None, "tristeza") == "negativo"
        assert normalizar_valencia_actual(None, "neutral") == "neutro"


class TestConstruirPerfil:
    def test_sen_historial(self):
        perfil = construir_perfil_usuario(movies_df=[{"movieId": "1", "genres": "Drama"}], history_rows=[])
        assert perfil.tiene_historial is False
        assert perfil.zona_confort == set()

    def test_idf_fai_que_o_xenero_raro_domine_a_zona_de_confort(self):
        # Catálogo: Drama común (2/4), Western raro (1/4).
        movies = [
            {"movieId": "1", "genres": "Drama"},
            {"movieId": "2", "genres": "Drama"},
            {"movieId": "3", "genres": "Comedy"},
            {"movieId": "4", "genres": "Western"},
        ]
        # O usuario viu un Drama (común) e un Western (raro).
        history = [
            {"movie_id": "1", "user_rating": 5.0},
            {"movie_id": "4", "user_rating": 5.0},
        ]
        perfil = construir_perfil_usuario(movies, history)

        assert perfil.tiene_historial is True
        # Malia velos por igual, o IDF dálle máis peso ao Western.
        assert perfil.probabilidades_generos["Western"] > perfil.probabilidades_generos["Drama"]
        # A zona de confort (acumulado ≥ 40 %) queda dominada polo xénero raro.
        assert perfil.zona_confort == {"Western"}
