pub fn has_pem_certificate_marker(value: &str) -> bool {
    value.contains("-----BEGIN CERTIFICATE-----") && value.contains("-----END CERTIFICATE-----")
}
