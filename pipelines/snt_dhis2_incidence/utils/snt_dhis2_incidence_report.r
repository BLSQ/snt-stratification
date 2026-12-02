# Load base utils
source(file.path("~/workspace/shared/r", "snt_utils.r"))

# Load snt_palettes
source(file.path("~/workspace/shared/r", "snt_palettes.r"))


#' Get the Incidence Scale Breaks
#'
#' Takes the break values from the `SCALE` of the `INCIDENCE_CRUDE` layer in
#' the SNT metadata master list, or the default breaks when no master list is
#' given or the layer has no `SCALE`.
#'
#' @param metadata_json List or NULL. Parsed SNT metadata master list
#'   (`catalogs/SNT_metadata_master.json`). NULL uses the defaults.
#' @param default_breaks Numeric vector. Breaks used when `metadata_json` gives
#'   none: the master list's `INCIDENCE_CRUDE` scale. Default:
#'   c(50, 150, 250, 350, 450, 1000).
#' @return Numeric vector of break values, ascending.
#'
#' @export
get_incidence_breaks <- function(metadata_json = NULL, default_breaks = c(50, 150, 250, 350, 450, 1000)) {
    break_vals <- as.numeric(unlist(metadata_json$INCIDENCE_CRUDE$SCALE, use.names = FALSE))

    if (length(break_vals) == 0) {
        log_msg("No INCIDENCE_CRUDE scale in the SNT metadata: using the default incidence breaks.")
        break_vals <- default_breaks
    }

    log_msg(paste0("Incidence scale break values: ", paste(break_vals, collapse = ", ")))
    break_vals
}
