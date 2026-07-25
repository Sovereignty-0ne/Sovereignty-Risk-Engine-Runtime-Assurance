use super::certificate::has_pem_certificate_marker;

pub fn validate_presented_certificate(pem: &str, verification_required: bool) -> Result<(), &'static str> {
    if !verification_required { return Ok(()); }
    if has_pem_certificate_marker(pem) { Ok(()) } else { Err("certificate format validation failed") }
}
