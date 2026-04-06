resource "aws_security_group" "database_sg" {
  name        = "${var.project_prefix}-db-sg"
  description = "Permite acceso a las BD solo desde mi IP"
  vpc_id      = aws_vpc.main.id

  # Postgres
  ingress {
    from_port   = 5432
    to_port     = 5432
    protocol    = "tcp"
    cidr_blocks = ["${var.my_ip}/32"] # SOLO TU IP
  }

  # Redshift
  ingress {
    from_port   = 5439
    to_port     = 5439
    protocol    = "tcp"
    cidr_blocks = ["${var.my_ip}/32"] # SOLO TU IP
  }

  # Tráfico de salida (puede quedar abierto)
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}
