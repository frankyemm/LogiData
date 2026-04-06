resource "aws_db_subnet_group" "main" {

  name = "${var.project_prefix}-db-subnet-group"

  subnet_ids = [
    aws_subnet.subnet_a.id,
    aws_subnet.subnet_b.id
  ]

  tags = {
    Name = "${var.project_prefix}-db-subnet-group"
  }
}

resource "aws_db_instance" "postgres" {
  identifier = "${var.project_prefix}-postgres"

  engine         = "postgres"
  instance_class = "db.t3.micro"

  allocated_storage = 20

  username = "franky_admin"
  password = var.db_password

  db_subnet_group_name   = aws_db_subnet_group.main.name
  vpc_security_group_ids = [aws_security_group.database_sg.id]

  publicly_accessible = true
  skip_final_snapshot = true
}

resource "aws_redshiftserverless_namespace" "warehouse" {
  namespace_name      = "${var.project_prefix}-namespace"
  db_name             = "analytics"
  admin_username      = "franky_admin"
  admin_user_password = var.db_password
  iam_roles           = [aws_iam_role.redshift_role.arn]
}

# El Workgroup de Redshift Serverless
resource "aws_redshiftserverless_workgroup" "warehouse" {
  depends_on     = [aws_redshiftserverless_namespace.warehouse]
  namespace_name = aws_redshiftserverless_namespace.warehouse.namespace_name
  workgroup_name = "${var.project_prefix}-workgroup"
  
  base_capacity = 8
  
  subnet_ids =[
    aws_subnet.subnet_a.id,
    aws_subnet.subnet_b.id
  ]
  
  security_group_ids  =[aws_security_group.database_sg.id]
  publicly_accessible = true
}
