# The web demo as an image that holds only its static files, no runtime: the server's deployer
# copies /site into its static file server after checking the image's Cosign signature. Context: web/.
FROM scratch
COPY dist/ /site/
