# [Doomerfall] Writes OUT with a hash of the gun-drawing source files (FILES, relative to SRC), so the saved gun drawing
# data (dd_tint.cpp's cache files) is kept by any build that does not change them and remade by one that does.
# Run at build time by the custom command in CMakeLists.txt. The file is rewritten only when the hash changes.
string( REPLACE "+" ";" files "${FILES}" )
set( all "" )
foreach( f ${files} )
	file( SHA256 "${SRC}/${f}" h )
	string( APPEND all "${f}:${h};" )
endforeach()
string( SHA256 hash "${all}" )
set( text "#define DD_GUNDRAW_SOURCES \"${hash}\"\n" )
set( old "" )
if( EXISTS "${OUT}" )
	file( READ "${OUT}" old )
endif()
if( NOT old STREQUAL text )
	file( WRITE "${OUT}" "${text}" )
endif()
