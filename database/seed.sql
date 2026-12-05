INSERT INTO usuario (id, nome, streak_atual)
VALUES (1, 'Estudante', 3);

INSERT INTO carteira (id, usuario_id, saldo)
VALUES (1, 1, 150);

INSERT INTO item (emoji, nome, descricao, custo, quantidade_comprada, data_criacao)
VALUES
    ('☕', 'Café Especial', 'Uma pausa merecida para recarregar o foco nos estudos.', 30, 0, '2026-01-01 09:00:00'),
    ('🎮', '30 Minutos de Jogo', 'Meia hora livre para jogar sem culpa após cumprir metas.', 50, 0, '2026-01-02 10:00:00'),
    ('🍫', 'Chocolate Favorito', 'Um doce como recompensa por manter a consistência.', 25, 0, '2026-01-03 11:00:00'),
    ('🎬', 'Episódio de Série', 'Assista a um episódio da sua série preferida hoje.', 75, 0, '2026-01-04 12:00:00'),
    ('🍕', 'Noite da Pizza', 'Recompensa especial para celebrar uma grande semana.', 200, 0, '2026-01-05 13:00:00');
