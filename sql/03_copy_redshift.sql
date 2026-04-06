COPY dim_cliente FROM 's3://logidata-franky-gold/dim_cliente/' IAM_ROLE 'arn:aws:iam::028884227712:role/logidata-franky-redshift-role' FORMAT AS PARQUET;
COPY dim_producto FROM 's3://logidata-franky-gold/dim_producto/' IAM_ROLE 'arn:aws:iam::028884227712:role/logidata-franky-redshift-role' FORMAT AS PARQUET;
COPY dim_tiempo FROM 's3://logidata-franky-gold/dim_tiempo/' IAM_ROLE 'arn:aws:iam::028884227712:role/logidata-franky-redshift-role' FORMAT AS PARQUET;
COPY fact_pedidos FROM 's3://logidata-franky-gold/fact_pedidos/' IAM_ROLE 'arn:aws:iam::028884227712:role/logidata-franky-redshift-role' FORMAT AS PARQUET;
