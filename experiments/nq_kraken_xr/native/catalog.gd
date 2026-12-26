extends RefCounted
## Discovery directory, not a claim that every provider is connected or open-licensed.
## Feed names must match telemetry.gd. Catalog URLs are reference links only.
const ENTRIES = [
	["Earth & climate","NASA EONET","https://eonet.gsfc.nasa.gov/","aggregate"],
	["Earth & climate","NOAA Kp","https://www.swpc.noaa.gov/","aggregate"],
	["Earth & climate","USGS earthquakes","https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php","aggregate"],
	["Earth & climate","NASA Earthdata","https://www.earthdata.nasa.gov/","varies"],
	["Earth & climate","NOAA NCEI","https://www.ncei.noaa.gov/","varies"],
	["Earth & climate","Copernicus Climate Data Store","https://cds.climate.copernicus.eu/","account"],
	["Earth & climate","ESA Earth Online","https://earth.esa.int/","varies"],
	["Earth & climate","IPCC Data Distribution Centre","https://www.ipcc-data.org/","varies"],
	["Earth & climate","World Meteorological Organization","https://wmo.int/","varies"],
	["Earth & climate","PANGAEA","https://www.pangaea.de/","varies"],
	["Earth & climate","NSIDC","https://nsidc.org/data","varies"],
	["Earth & climate","Global Carbon Project","https://globalcarbonproject.org/","varies"],
	["Space & astronomy","NASA Exoplanet Archive","https://exoplanetarchive.ipac.caltech.edu/","aggregate"],
	["Space & astronomy","NASA Open APIs","https://api.nasa.gov/","key"],
	["Space & astronomy","NASA Planetary Data System","https://pds.nasa.gov/","varies"],
	["Space & astronomy","NASA HEASARC","https://heasarc.gsfc.nasa.gov/","varies"],
	["Space & astronomy","ESA Gaia Archive","https://gea.esac.esa.int/archive/","varies"],
	["Space & astronomy","MAST astronomy archive","https://archive.stsci.edu/","varies"],
	["Space & astronomy","SIMBAD astronomical database","https://simbad.cds.unistra.fr/simbad/","varies"],
	["Space & astronomy","VizieR catalogs","https://vizier.cds.unistra.fr/","varies"],
	["Space & astronomy","ESO Science Archive","https://archive.eso.org/","varies"],
	["Space & astronomy","NASA Astrophysics Data System","https://ui.adsabs.harvard.edu/","varies"],
	["Public data & economics","World Bank population","https://data.worldbank.org/indicator/SP.POP.TOTL","aggregate"],
	["Public data & economics","Data.gov USA","https://data.gov/","key or web"],
	["Public data & economics","European data portal","https://data.europa.eu/","varies"],
	["Public data & economics","UNdata","https://data.un.org/","varies"],
	["Public data & economics","OECD Data Explorer","https://data-explorer.oecd.org/","varies"],
	["Public data & economics","IMF Data","https://data.imf.org/","varies"],
	["Public data & economics","US Census data","https://data.census.gov/","varies"],
	["Public data & economics","FRED economic data","https://fred.stlouisfed.org/","key or web"],
	["Public data & economics","Bureau of Labor Statistics","https://www.bls.gov/data/","varies"],
	["Public data & economics","Bureau of Economic Analysis","https://www.bea.gov/data","varies"],
	["Public data & economics","Our World in Data","https://ourworldindata.org/","varies"],
	["Public data & economics","UK Data Service","https://ukdataservice.ac.uk/","varies"],
	["Public data & economics","Canada Open Government","https://open.canada.ca/","varies"],
	["Public data & economics","Australia data.gov.au","https://data.gov.au/","varies"],
	["Public data & economics","India Open Government Data","https://data.gov.in/","varies"],
	["Public data & economics","FAOSTAT","https://www.fao.org/faostat/","varies"],
	["Research & knowledge","Crossref works","https://www.crossref.org/documentation/retrieve-metadata/rest-api/","aggregate"],
	["Research & knowledge","OpenAlex","https://openalex.org/","varies"],
	["Research & knowledge","DataCite Commons","https://commons.datacite.org/","varies"],
	["Research & knowledge","Zenodo","https://zenodo.org/","varies"],
	["Research & knowledge","Harvard Dataverse","https://dataverse.harvard.edu/","varies"],
	["Research & knowledge","arXiv","https://arxiv.org/","varies"],
	["Research & knowledge","OpenAIRE","https://explore.openaire.eu/","varies"],
	["Research & knowledge","Directory of Open Access Journals","https://doaj.org/","varies"],
	["Research & knowledge","CORE research","https://core.ac.uk/","varies"],
	["Research & knowledge","Wikidata","https://www.wikidata.org/","varies"],
	["Research & knowledge","Wikipedia","https://www.wikipedia.org/","varies"],
	["Research & knowledge","Internet Archive","https://archive.org/","varies"],
	["Research & knowledge","Library of Congress","https://www.loc.gov/","varies"],
	["Research & knowledge","Europeana","https://www.europeana.eu/","varies"],
	["Research & knowledge","Open Library","https://openlibrary.org/","varies"],
	["Life science & health","GBIF biodiversity","https://www.gbif.org/","varies"],
	["Life science & health","Catalogue of Life","https://www.catalogueoflife.org/","varies"],
	["Life science & health","NCBI PubMed","https://pubmed.ncbi.nlm.nih.gov/","varies"],
	["Life science & health","NCBI GenBank","https://www.ncbi.nlm.nih.gov/genbank/","varies"],
	["Life science & health","UniProt","https://www.uniprot.org/","varies"],
	["Life science & health","Ensembl","https://www.ensembl.org/","varies"],
	["Life science & health","RCSB Protein Data Bank","https://www.rcsb.org/","varies"],
	["Life science & health","WHO Global Health Observatory","https://www.who.int/data/gho","varies"],
	["Life science & health","CDC public data","https://data.cdc.gov/","varies"],
	["Life science & health","ClinicalTrials.gov","https://clinicaltrials.gov/","varies"],
	["Life science & health","UNICEF Data","https://data.unicef.org/","varies"],
	["Life science & health","Ocean Biodiversity Information System","https://obis.org/","varies"],
	["Materials & computing","NIST Chemistry WebBook","https://webbook.nist.gov/chemistry/","varies"],
	["Materials & computing","Materials Project","https://materialsproject.org/","account/key"],
	["Materials & computing","PubChem","https://pubchem.ncbi.nlm.nih.gov/","varies"],
	["Materials & computing","OpenML","https://www.openml.org/","varies"],
	["Materials & computing","UCI ML Repository","https://archive.ics.uci.edu/","varies"],
	["Materials & computing","Hugging Face Datasets","https://huggingface.co/datasets","varies"],
	["Materials & computing","Kaggle Datasets","https://www.kaggle.com/datasets","account/varies"],
	["Energy & oceans","US EIA","https://www.eia.gov/opendata/","key or web"],
	["Energy & oceans","IRENA statistics","https://www.irena.org/Data","varies"],
	["Energy & oceans","NOAA Ocean Data","https://www.ncei.noaa.gov/products/ocean-data","varies"],
	["Energy & oceans","EMODnet","https://emodnet.ec.europa.eu/","varies"],
	["Energy & oceans","World Ocean Atlas","https://www.ncei.noaa.gov/products/world-ocean-atlas","varies"],
	["Energy & oceans","International Energy Agency data","https://www.iea.org/data-and-statistics","varies; some paid"],
	["Catalog discovery","Google Dataset Search","https://datasetsearch.research.google.com/","web"],
	["Catalog discovery","re3data research repositories","https://www.re3data.org/","varies"],
	["Catalog discovery","Registry of Open Data on AWS","https://registry.opendata.aws/","varies; usage costs possible"],
	["Catalog discovery","Public Dataset Program Google Cloud","https://cloud.google.com/public-datasets","varies; usage costs possible"],
	["Catalog discovery","Open Data Network","https://www.opendatanetwork.com/","varies"],
	["Catalog discovery","Data Commons","https://datacommons.org/","varies"],
	["Catalog discovery","Research Data Australia","https://researchdata.edu.au/","varies"],
	["Catalog discovery","GEO data repository","https://www.ncbi.nlm.nih.gov/geo/","varies"]
]

static func search(query: String = "") -> Array:
	var out: Array = []
	var q = query.strip_edges().to_lower()
	for r in ENTRIES:
		if q.is_empty() or (" ".join(r)).to_lower().contains(q):
			out.append({"category":r[0],"name":r[1],"portal":r[2],"access":r[3],"integration":"aggregate adapter" if r[3]=="aggregate" else "catalog only","license":"Check dataset-specific terms"})
	return out

static func pages() -> Array:
	var result: Array = []
	var section: Array = []
	var category = ""
	for r in ENTRIES:
		if r[0] != category or section.size() >= 4:
			if not section.is_empty():
				result.append([category,section])
			category = r[0]
			section = []
		section.append(r[1] + (" [feed]" if r[3]=="aggregate" else " [catalog]"))
	if not section.is_empty():
		result.append([category,section])
	return result
