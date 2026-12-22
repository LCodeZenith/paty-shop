-- ============================================================================
-- PATY SHOP (Caju, Rio de Janeiro) — Modelagem Relacional MySQL 8
-- ============================================================================

-- 1. Usuários (equipe interna)
CREATE TABLE IF NOT EXISTS usuarios (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nome VARCHAR(100) NOT NULL,
    email VARCHAR(120) NOT NULL UNIQUE,
    senha_hash VARCHAR(255) NOT NULL,
    cargo ENUM('admin', 'atendente', 'tosador') NOT NULL DEFAULT 'atendente',
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. Clientes (tutores do Caju e região)
CREATE TABLE IF NOT EXISTS clientes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nome VARCHAR(120) NOT NULL,
    telefone VARCHAR(20) NOT NULL,
    endereco VARCHAR(200),
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. Pets vinculados aos tutores (relacionamento 1:N)
CREATE TABLE IF NOT EXISTS pets (
    id INT AUTO_INCREMENT PRIMARY KEY,
    cliente_id INT NOT NULL,
    nome VARCHAR(80) NOT NULL,
    especie ENUM('Cachorro', 'Gato', 'Outro') NOT NULL DEFAULT 'Cachorro',
    raca VARCHAR(80),
    porte ENUM('P', 'M', 'G') NOT NULL DEFAULT 'M',
    observacoes TEXT,
    FOREIGN KEY (cliente_id) REFERENCES clientes(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. Catálogo de Serviços (Banho & Tosa)
CREATE TABLE IF NOT EXISTS servicos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nome VARCHAR(100) NOT NULL,
    preco DECIMAL(10, 2) NOT NULL,
    duracao_min INT NOT NULL DEFAULT 60
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 5. Agenda de Banho & Tosa
CREATE TABLE IF NOT EXISTS agendamentos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    pet_id INT NOT NULL,
    servico_id INT NOT NULL,
    usuario_id INT NOT NULL,
    data_hora DATETIME NOT NULL,
    status ENUM('Agendado', 'Em andamento', 'Concluido', 'Cancelado') NOT NULL DEFAULT 'Agendado',
    valor_cobrado DECIMAL(10, 2) NOT NULL,
    observacoes VARCHAR(255),
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_agenda_data (data_hora),
    INDEX idx_agenda_status (status),
    FOREIGN KEY (pet_id) REFERENCES pets(id) ON DELETE CASCADE,
    FOREIGN KEY (servico_id) REFERENCES servicos(id),
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 6. Produtos (Estoque da Loja)
CREATE TABLE IF NOT EXISTS produtos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nome VARCHAR(120) NOT NULL,
    categoria ENUM('Racao', 'Higiene', 'Medicamento', 'Acessorio', 'Petisco') NOT NULL,
    preco_custo DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    preco_venda DECIMAL(10, 2) NOT NULL,
    quantidade INT NOT NULL DEFAULT 0,
    estoque_minimo INT NOT NULL DEFAULT 5,
    atualizado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 7. Auditoria de Movimentações de Estoque
CREATE TABLE IF NOT EXISTS movimentacoes_estoque (
    id INT AUTO_INCREMENT PRIMARY KEY,
    produto_id INT NOT NULL,
    usuario_id INT NOT NULL,
    tipo ENUM('ENTRADA', 'SAIDA') NOT NULL,
    quantidade INT NOT NULL,
    motivo VARCHAR(150),
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_mov_criado (criado_em),
    FOREIGN KEY (produto_id) REFERENCES produtos(id) ON DELETE CASCADE,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================================
-- SEED INICIAL (Dados realistas para demonstração no portfólio)
-- ============================================================================

INSERT IGNORE INTO servicos (id, nome, preco, duracao_min) VALUES
(1, 'Banho Completo (Porte P)', 45.00, 45),
(2, 'Banho Completo (Porte M/G)', 65.00, 60),
(3, 'Banho + Tosa Higiênica', 75.00, 60),
(4, 'Banho + Tosa na Tesoura', 110.00, 90),
(5, 'Hidratação de Pelos + Corte de Unhas', 35.00, 30);

INSERT IGNORE INTO produtos (id, nome, categoria, preco_custo, preco_venda, quantidade, estoque_minimo) VALUES
(1, 'Ração Golden Fórmula Cães Adultos 15kg', 'Racao', 115.00, 159.90, 8, 4),
(2, 'Ração Whiskas Gatos Castrados 3kg', 'Racao', 42.00, 64.90, 2, 5),
(3, 'Shampoo Neutro Sanol Dog 500ml', 'Higiene', 14.50, 26.00, 12, 5),
(4, 'Antipulgas NexGard 10 a 25kg', 'Medicamento', 78.00, 112.00, 3, 4),
(5, 'Coleira Peitoral Antipuxão M', 'Acessorio', 25.00, 54.90, 6, 3),
(6, 'Petisco Bifinho Carne 500g', 'Petisco', 12.00, 22.90, 4, 5);

INSERT IGNORE INTO clientes (id, nome, telefone, endereco) VALUES
(1, 'Mariana Silva', '(21) 99812-3344', 'Rua Monsenhor Manuel Gomes, 210 - Caju'),
(2, 'Carlos Eduardo Souza', '(21) 98745-1122', 'Rua General Sampaio, 88 - Caju'),
(3, 'Fernanda Oliveira', '(21) 97654-9900', 'Rua Carlos Seidl, 415 - Caju');

INSERT IGNORE INTO pets (id, cliente_id, nome, especie, raca, porte, observacoes) VALUES
(1, 1, 'Thor', 'Cachorro', 'Shih Tzu', 'P', 'Sensível a secador muito quente'),
(2, 1, 'Mia', 'Gato', 'SRD', 'P', 'Calma no banho'),
(3, 2, 'Caramelo', 'Cachorro', 'SRD', 'M', 'Adora petisco depois da tosa'),
(4, 3, 'Luna', 'Cachorro', 'Golden Retriever', 'G', 'Usar shampoo hipoalergênico');
